#!/usr/bin/env python3
"""
M3 — Text <-> Table mismatch injection.

Inject lỗi vào MỘT số trong claim_text trong khi GIỮ NGUYÊN bảng, sao cho mâu
thuẫn nằm ngay trong document (anchor = ô bảng). Mỗi lỗi được phân loại theo
độ khó để đo ranh giới rule-vs-LLM:

  - DIRECT      : số text khớp đúng 1 ô bảng (raw)        -> rule_detectable=True
  - DIRECT-broken: chỉ khớp sau khi re-join số bị parser cắt vỡ
                                                          -> False, parse_artifact
  - AGGREGATE   : số text là average/max/... của nhiều ô  -> False, semantic

Field `rule_fail_reason` tách 2 nguyên nhân rule thua:
  - "parse_artifact": rule thua vì parser của MÌNH cắt vỡ số (bug hạ tầng)
  - "semantic"      : rule thua vì lỗi bản chất cần hiểu ngôn ngữ (đất LLM)
Lúc eval, loại "parse_artifact" khỏi bằng chứng "LLM > rule" để claim thesis
miễn nhiễm phản biện "tại parser dở".

Input:
  data/paper_collection/claims/usable_claims.jsonl
Output:
  data/paper_collection/synthetic_errors/m3/corrupted_claims.jsonl
  data/paper_collection/synthetic_errors/m3/labels.jsonl
  data/paper_collection/synthetic_errors/m3/injection_summary.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

# Tái dùng helper đã kiểm thử của pipeline inject 3-rule.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_usable_synthetic_errors import (  # noqa: E402
    HYPERPARAMETER_TERMS,
    METRIC_KEYWORDS,
    contains_any,
    find_occurrences,
    load_jsonl,
    parse_decimal,
    perturb_value,
    replace_span,
    write_jsonl,
)

DEFAULT_INPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_OUTPUT_DIR = Path("data/paper_collection/synthetic_errors/m3")

INJECTION_RULE = "m3_text_table_mismatch"
ERROR_TYPE = "text_table_mismatch"

AGGREGATE_KEYWORDS = {
    "average",
    "avg",
    "mean",
    "on average",
    "up to",
    "upto",
    "overall",
    "total",
    "maximum",
    "minimum",
    "median",
    "across all",
}
WINDOW = 80  # ký tự mỗi bên quanh số để đọc ngữ cảnh

_DECIMAL_TOKEN = re.compile(r"^\d+\.\d+$")
_SHORT_INT_TOKEN = re.compile(r"^\d{1,3}$")


def table_cell_values(claim: dict) -> list[Decimal]:
    """Các ô bảng đã parse (raw), dạng Decimal."""
    out: list[Decimal] = []
    for table in claim.get("evidence_tables", []):
        for token in table.get("numbers", []):
            parsed = parse_decimal(str(token))
            if parsed is not None:
                out.append(parsed)
    return out


def rejoin_cell_values(claim: dict) -> set[Decimal]:
    """
    Heuristic cứu số bị parser cắt vỡ: '39.804' -> ['39.8','04'].
    Ghép token thập phân với token số ngắn liền sau. CHỈ dùng để PHÂN LOẠI
    (đánh dấu parse_artifact), KHÔNG dùng để tạo lỗi -> ghép sai vài ca chỉ
    ảnh hưởng nhãn reason, không phá injection.
    """
    out: set[Decimal] = set()
    for table in claim.get("evidence_tables", []):
        tokens = [str(t).strip() for t in table.get("numbers", [])]
        for i in range(len(tokens) - 1):
            a, b = tokens[i], tokens[i + 1]
            if _DECIMAL_TOKEN.match(a) and _SHORT_INT_TOKEN.match(b):
                candidate = parse_decimal(a + b)
                if candidate is not None:
                    out.add(candidate)
    return out


def classify_value(
    parsed_value: Decimal,
    window_text: str,
    raw_cells: list[Decimal],
    rejoin_cells: set[Decimal],
) -> tuple[str, bool, str | None] | None:
    """
    Trả (subtype, rule_detectable, rule_fail_reason) hoặc None nếu không inject.
    """
    raw_matches = [c for c in raw_cells if c == parsed_value]
    if len(raw_matches) == 1:
        return ("direct", True, None)
    if len(raw_matches) > 1:
        return None  # bẫy 9: trùng nhiều ô -> ambiguous -> bỏ

    if parsed_value in rejoin_cells:
        return ("direct", False, "parse_artifact")

    has_aggregate = contains_any(window_text, AGGREGATE_KEYWORDS)
    has_metric = contains_any(window_text, METRIC_KEYWORDS)
    if has_aggregate and has_metric:
        return ("aggregate", False, "semantic")

    return None  # không khớp ô + không aggregate -> tránh lỗi unfair


SUSPECT_VAR_ASSIGN_RE = re.compile(r"\b[A-Za-z]\s*=\s*\d")


def is_suspect_aggregate(window_text: str, parsed: Decimal, text_value: str) -> bool:
    """
    Guard NHẸ (không tính toán) gắn cờ ca aggregate có vẻ KHÔNG phải kết quả tổng
    hợp thật: hyperparam (P=5), threshold/cutoff, số nguyên nhỏ không %. Dính ->
    suspect_label=True -> eval loại khỏi điểm (KHÔNG vứt data). Xem điểm 5 chốt với user.
    """
    lowered = window_text.lower()
    if contains_any(window_text, HYPERPARAMETER_TERMS):
        return True
    if SUSPECT_VAR_ASSIGN_RE.search(window_text):
        return True
    if "threshold" in lowered or "cutoff" in lowered:
        return True
    # BOUND/so sánh mô tả ("scores above 80", "over 0.025"): số là ngưỡng, không
    # phải kết quả tổng hợp. Dùng chuỗi có khoảng trắng để né "overall"/"understand".
    if any(b in lowered for b in (" above ", " below ", " over ", " under ",
                                  "at least", "at most", "more than", "less than",
                                  "greater than", "fewer than", "exceed")):
        return True
    has_percent = "%" in text_value or "\\%" in text_value
    if parsed == parsed.to_integral_value() and parsed <= Decimal("30") and not has_percent:
        return True
    return False


def choose_m3_injection(claim: dict) -> dict | None:
    text = claim["claim_text"]
    raw_cells = table_cell_values(claim)
    if not raw_cells:
        return None
    rejoin_cells = rejoin_cell_values(claim)

    for occ in find_occurrences(claim):  # đã sort theo score giảm dần
        parsed = parse_decimal(occ.text_value)
        if parsed is None:
            continue
        window_text = text[max(0, occ.start - WINDOW) : min(len(text), occ.end + WINDOW)]
        verdict = classify_value(parsed, window_text, raw_cells, rejoin_cells)
        if verdict is None:
            continue
        subtype, rule_detectable, reason = verdict

        modified_value = perturb_value(occ.text_value, INJECTION_RULE)
        if modified_value is None:
            continue
        parsed_modified = parse_decimal(modified_value)
        # giá trị mới không được vô tình trùng 1 ô khác -> tạo anchor giả
        if parsed_modified is not None and parsed_modified in raw_cells:
            modified_value = perturb_value(modified_value, INJECTION_RULE) or modified_value
        modified_text = replace_span(text, occ.start, occ.end, modified_value)
        if modified_text == text:
            continue

        matched_cell = str(parsed) if subtype == "direct" else None
        matched_label = None
        if claim.get("evidence_tables"):
            matched_label = claim["evidence_tables"][0].get("label")

        suspect_label = subtype == "aggregate" and is_suspect_aggregate(
            window_text, parsed, occ.text_value
        )

        return {
            "subtype": subtype,
            "rule_detectable": rule_detectable,
            "rule_fail_reason": reason,
            "suspect_label": suspect_label,
            "original_value": occ.text_value,
            "modified_value": modified_value,
            "modified_text": modified_text,
            "target_number_index": occ.start,
            "matched_cell": matched_cell,
            "matched_table_label": matched_label,
        }

    return None


def build_rows(claims: list[dict], limit_per_paper: int) -> tuple[list[dict], list[dict], dict]:
    counts_by_paper: Counter[str] = Counter()
    corrupted_rows: list[dict] = []
    label_rows: list[dict] = []
    subtype_counts: Counter[str] = Counter()
    reason_counts: Counter[str] = Counter()
    detectable_counts: Counter[str] = Counter()

    for claim in claims:
        if not (claim.get("referenced_labels") and claim.get("evidence_tables")):
            continue
        paper_id = claim["paper_id"]
        if counts_by_paper[paper_id] >= limit_per_paper:
            continue
        inj = choose_m3_injection(claim)
        if inj is None:
            continue

        error_id = f"{claim['claim_id']}_m3_err"
        corrupted_rows.append(
            {
                "error_id": error_id,
                "claim_id": claim["claim_id"],
                "paper_id": paper_id,
                "section_id": claim.get("section_id"),
                "section_title": claim.get("section_title"),
                "original_text": claim["claim_text"],
                "modified_text": inj["modified_text"],
                "source": claim.get("source"),
                "injection_rule": INJECTION_RULE,
                "detect_mode": "M3",
                "evidence_table_ids": claim.get("evidence_table_ids"),
                "evidence_tables": claim.get("evidence_tables", []),
            }
        )
        label_rows.append(
            {
                "error_id": error_id,
                "claim_id": claim["claim_id"],
                "paper_id": paper_id,
                "section_id": claim.get("section_id"),
                "section_title": claim.get("section_title"),
                "detect_mode": "M3",
                "error_type": ERROR_TYPE,
                "m3_subtype": inj["subtype"],
                "original_value": inj["original_value"],
                "modified_value": inj["modified_value"],
                "matched_cell": inj["matched_cell"],
                "matched_table_label": inj["matched_table_label"],
                "label": "inconsistent",
                "injection_rule": INJECTION_RULE,
                "target_number_index": inj["target_number_index"],
                "rule_detectable": inj["rule_detectable"],
                "rule_fail_reason": inj["rule_fail_reason"],
                "suspect_label": inj["suspect_label"],
                "explanation": (
                    f"Changed a {inj['subtype']} value reported in text from "
                    f"{inj['original_value']} to {inj['modified_value']} while the "
                    f"referenced table was left unchanged."
                ),
            }
        )
        counts_by_paper[paper_id] += 1
        subtype_counts[inj["subtype"]] += 1
        reason_counts[inj["rule_fail_reason"] or "none"] += 1
        detectable_counts[str(inj["rule_detectable"])] += 1

    summary = {
        "input_claims": len(claims),
        "m3_candidates": sum(
            1 for c in claims if c.get("referenced_labels") and c.get("evidence_tables")
        ),
        "corrupted_claims": len(corrupted_rows),
        "papers_with_errors": len({r["paper_id"] for r in corrupted_rows}),
        "by_subtype": dict(subtype_counts),
        "by_rule_detectable": dict(detectable_counts),
        "by_rule_fail_reason": dict(reason_counts),
        "input_file": str(DEFAULT_INPUT),
        "note": "M3 text<->table injection; Q1=A (direct+aggregate), Q2=rejoin+rule_fail_reason.",
    }
    return corrupted_rows, label_rows, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inject M3 text<->table mismatch errors.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--limit-per-paper", type=int, default=5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    claims = load_jsonl(args.input)
    corrupted_rows, label_rows, summary = build_rows(claims, args.limit_per_paper)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.output_dir / "corrupted_claims.jsonl", corrupted_rows)
    write_jsonl(args.output_dir / "labels.jsonl", label_rows)
    (args.output_dir / "injection_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Input claims:      {summary['input_claims']}")
    print(f"M3 candidates:     {summary['m3_candidates']}")
    print(f"Corrupted claims:  {summary['corrupted_claims']}")
    print(f"By subtype:        {summary['by_subtype']}")
    print(f"By rule_detectable:{summary['by_rule_detectable']}")
    print(f"By fail_reason:    {summary['by_rule_fail_reason']}")
    print(f"Output dir:        {args.output_dir}")


if __name__ == "__main__":
    main()
