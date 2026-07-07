#!/usr/bin/env python3
"""
M2 — Range / domain-constraint violation injection.

Đẩy MỘT số ra NGOÀI miền hợp lệ của nó (percentage [0,100], metric/prob [0,1])
để giá trị tự mâu thuẫn với kiến thức miền. Anchor = DOMAIN BOUND (không phải số
khác trong doc), nên rule `if value > bound` bắt được ~100% -> M2 là mode "sàn"
để đối chiếu với M3 (đo đóng góp thật của module LLM).

Pipeline anchor 5-step (xem temp/05062026/anchor_rule_spec_per_mode.md §3):
  STEP 1  phân loại số -> có bound không (percentage / metric-unit), else SKIP
  STEP 2  verify gốc nằm TRONG bound (data đã lỗi sẵn -> SKIP)
  STEP 3  anchor = domain bound
  STEP 4  inject đẩy ra ngoài bound
  STEP 5  label rule_detectable=True (domain violation, rule luôn bắt)

Input:
  data/paper_collection/claims/usable_claims.jsonl
Output:
  data/paper_collection/synthetic_errors/m2/corrupted_claims.jsonl
  data/paper_collection/synthetic_errors/m2/labels.jsonl
  data/paper_collection/synthetic_errors/m2/injection_summary.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

# Tái dùng helper đã kiểm thử của pipeline inject 3-rule (DRY).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_usable_synthetic_errors import (  # noqa: E402
    HYPERPARAMETER_TERMS,
    IMPROVEMENT_KEYWORDS,
    METRIC_KEYWORDS,
    P_VALUE_RE,
    contains_any,
    find_occurrences,
    format_like,
    load_jsonl,
    parse_decimal,
    replace_span,
    write_jsonl,
)

DEFAULT_INPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_OUTPUT_DIR = Path("data/paper_collection/synthetic_errors/m2")

INJECTION_RULE = "m2_range_violation"
ERROR_TYPE = "domain_bound_violation"

WINDOW = 80  # ký tự mỗi bên quanh số để đọc ngữ cảnh
# Ngữ cảnh % TƯƠNG ĐỐI: không bị chặn 100 -> tránh inject "lỗi giả" (bẫy #1)
RELATIVE_TERMS = {
    "relative",
    "relatively",
    "speedup",
    "speed-up",
    "faster",
    "slower",
    "reduction",
    "compared",
}
# Metric THỰC SỰ bị chặn [0,1] — loại loss/score/rate/error/performance (perplexity,
# BLEU×100, loss ∈ [0,∞) KHÔNG chặn 1). Dùng cho nhánh metric_unit để tránh lỗi giả.
BOUNDED_METRIC_KEYWORDS = {"accuracy", "acc", "f1", "auc", "roc", "precision", "recall", "map"}


def _has_pvalue_context(window: str) -> bool:
    """p-value để dành cho M4, không xử ở M2."""
    lowered = window.lower()
    return (
        "p-value" in lowered
        or "p value" in lowered
        or "significant" in lowered
        or P_VALUE_RE.search(window) is not None
    )


def classify_bound(text_value: str, window: str) -> tuple[str, tuple[Decimal, Decimal]] | None:
    """STEP 1-2: trả (kind, (low, high)) nếu số có bound + gốc hợp lệ, else None."""
    parsed = parse_decimal(text_value)
    if parsed is None:
        return None
    if contains_any(window, HYPERPARAMETER_TERMS):
        return None  # hyperparam/count -> không có bound miền

    # % TƯƠNG ĐỐI / delta ("improved by 0.3%", "increase of 2%") KHÔNG bị chặn 100
    is_relative = contains_any(window, RELATIVE_TERMS) or contains_any(window, IMPROVEMENT_KEYWORDS)

    has_percent = "%" in text_value or "\\%" in text_value
    if has_percent:
        if is_relative:
            return None  # delta/relative % -> bỏ, tránh "lỗi giả"
        if not contains_any(window, METRIC_KEYWORDS):
            return None  # chỉ nhận % là metric TUYỆT ĐỐI (accuracy/F1=X%), không phải số % bất kỳ
        if not (Decimal("0") <= parsed <= Decimal("100")):
            return None  # gốc đã ngoài bound (speedup/gain hợp lệ) -> bỏ
        return ("percentage", (Decimal("0"), Decimal("100")))

    # metric/probability thuộc [0,1] + ngữ cảnh metric BỊ CHẶN, KHÔNG phải p-value / delta
    if Decimal("0") <= parsed <= Decimal("1") and contains_any(window, BOUNDED_METRIC_KEYWORDS):
        if _has_pvalue_context(window) or is_relative:
            return None
        return ("metric_unit", (Decimal("0"), Decimal("1")))

    return None


def _push_out_of_bound(parsed: Decimal, kind: str) -> Decimal:
    """STEP 4: đẩy VỪA qua bound (đỡ lố hơn, vẫn vi phạm chắc để rule bắt)."""
    if kind == "percentage":
        new = parsed + Decimal("15")
        return new if new > Decimal("100") else Decimal("105")
    new = parsed + Decimal("0.15")
    return new if new > Decimal("1") else Decimal("1.05")


def choose_m2_injection(claim: dict) -> dict | None:
    text = claim["claim_text"]
    for occ in find_occurrences(claim):  # đã sort theo score giảm dần
        if occ.score < 0:
            continue
        window = text[max(0, occ.start - WINDOW) : min(len(text), occ.end + WINDOW)]
        verdict = classify_bound(occ.text_value, window)
        if verdict is None:
            continue
        kind, bound = verdict

        parsed = parse_decimal(occ.text_value)
        new_value = _push_out_of_bound(parsed, kind)
        modified_value = format_like(occ.text_value, new_value)
        if modified_value == occ.text_value:
            continue
        # verify lỗi THẬT ra ngoài bound: format số nguyên có thể kéo về trong bound (vd 0->1)
        mv = parse_decimal(modified_value)
        if mv is None or (Decimal(bound[0]) <= mv <= Decimal(bound[1])):
            continue
        modified_text = replace_span(text, occ.start, occ.end, modified_value)
        if modified_text == text:
            continue

        return {
            "kind": kind,
            "bound": [str(bound[0]), str(bound[1])],
            "original_value": occ.text_value,
            "modified_value": modified_value,
            "modified_text": modified_text,
            "target_number_index": occ.start,
        }
    return None


def build_rows(claims: list[dict], limit_per_paper: int) -> tuple[list[dict], list[dict], dict]:
    counts_by_paper: Counter[str] = Counter()
    kind_counts: Counter[str] = Counter()
    corrupted_rows: list[dict] = []
    label_rows: list[dict] = []

    for claim in claims:
        paper_id = claim["paper_id"]
        if counts_by_paper[paper_id] >= limit_per_paper:
            continue
        inj = choose_m2_injection(claim)
        if inj is None:
            continue

        error_id = f"{claim['claim_id']}_m2_err"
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
                "detect_mode": "M2",
            }
        )
        label_rows.append(
            {
                "error_id": error_id,
                "claim_id": claim["claim_id"],
                "paper_id": paper_id,
                "section_id": claim.get("section_id"),
                "section_title": claim.get("section_title"),
                "detect_mode": "M2",
                "error_type": ERROR_TYPE,
                "original_value": inj["original_value"],
                "modified_value": inj["modified_value"],
                "anchor": {"type": "domain_bound", "kind": inj["kind"], "bound": inj["bound"]},
                "label": "inconsistent",
                "injection_rule": INJECTION_RULE,
                "target_number_index": inj["target_number_index"],
                "rule_detectable": True,
                "rule_fail_reason": None,
                "explanation": (
                    f"Pushed a {inj['kind']} value from {inj['original_value']} to "
                    f"{inj['modified_value']}, outside its valid domain bound {inj['bound']}."
                ),
            }
        )
        counts_by_paper[paper_id] += 1
        kind_counts[inj["kind"]] += 1

    summary = {
        "input_claims": len(claims),
        "corrupted_claims": len(corrupted_rows),
        "papers_with_errors": len({r["paper_id"] for r in corrupted_rows}),
        "by_kind": dict(kind_counts),
        "by_rule_detectable": {"True": len(label_rows)},
        "input_file": str(DEFAULT_INPUT),
        "note": "M2 domain-bound violation; anchor = domain knowledge; rule_detectable=True (sàn).",
    }
    return corrupted_rows, label_rows, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inject M2 range/domain-bound violation errors.")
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
    print(f"Corrupted claims:  {summary['corrupted_claims']}")
    print(f"By kind:           {summary['by_kind']}")
    print(f"Output dir:        {args.output_dir}")


if __name__ == "__main__":
    main()
