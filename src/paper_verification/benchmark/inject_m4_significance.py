#!/usr/bin/env python3
"""
M4 — Significance ↔ p-value mismatch injection.

Đẩy p-value qua ngưỡng (>0.05) trong khi GIỮ NGUYÊN tuyên bố "significant", tạo
mâu thuẫn logic ngay trong câu. Anchor = từ "significant" (nằm trong doc), nên
detector đối chiếu được mà KHÔNG cần bản gốc.

Pipeline anchor 5-step (xem temp/05062026/anchor_rule_spec_per_mode.md §5):
  STEP 1  tìm CẶP "significant(ly)" + p-value cùng cụm (thiếu 1 vế -> SKIP)
  STEP 2  verify gốc nhất quán: significant => p <= 0.05 (sai/vùng xám -> SKIP)
  STEP 3  anchor = từ "significant"
  STEP 4  inject: đẩy p qua 0.05, giữ "significant"
  STEP 5  label rule_detectable=True

Bỏ qua (giữ đơn giản, M4 là mode minh hoạ ~6 ca):
  - phủ định "not/no/insignificant" (bẫy #2) -> SKIP
  - threshold ẩn "at the 0.01 level" (bẫy #1) -> dùng 0.05 cố định

Input:
  data/paper_collection/claims/usable_claims.jsonl
Output:
  data/paper_collection/synthetic_errors/m4/corrupted_claims.jsonl
  data/paper_collection/synthetic_errors/m4/labels.jsonl
  data/paper_collection/synthetic_errors/m4/injection_summary.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

# Tái dùng helper đã kiểm thử của pipeline inject 3-rule (DRY).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_usable_synthetic_errors import (  # noqa: E402
    P_VALUE_RE,
    format_like,
    load_jsonl,
    parse_decimal,
    replace_span,
    write_jsonl,
)

DEFAULT_INPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_OUTPUT_DIR = Path("data/paper_collection/synthetic_errors/m4")

INJECTION_RULE = "m4_significance_pvalue_mismatch"
ERROR_TYPE = "statistical_significance_mismatch"

THRESHOLD = Decimal("0.05")
WINDOW = 120  # ký tự mỗi bên quanh p-value để tìm tuyên bố significance

_SIGNIF_RE = re.compile(r"\bsignificant", re.IGNORECASE)
NEGATION_PHRASES = (
    "not significant",
    "no significant",
    "non-significant",
    "non significant",
    "insignificant",
    "not statistically significant",
    "no statistically significant",
)


def has_significance_claim(window: str) -> bool:
    """STEP 1: có tuyên bố 'significant' DƯƠNG (không phủ định) trong cụm không?"""
    lowered = window.lower()
    if _SIGNIF_RE.search(lowered) is None:
        return False
    if any(phrase in lowered for phrase in NEGATION_PHRASES):
        return False  # bẫy #2 phủ định -> bỏ
    return True


def choose_m4_injection(claim: dict) -> dict | None:
    text = claim["claim_text"]
    for match in P_VALUE_RE.finditer(text):
        p_text = match.group("value")
        p_val = parse_decimal(p_text)
        if p_val is None:
            continue

        window = text[max(0, match.start() - WINDOW) : min(len(text), match.end() + WINDOW)]
        if not has_significance_claim(window):
            continue  # thiếu vế significance -> không phải cặp M4

        # STEP 2 — verify gốc nhất quán: significant => p <= 0.05 (vùng xám 0.07 bị loại)
        if p_val > THRESHOLD:
            continue

        # STEP 4 — đẩy p qua ngưỡng (giữ "significant"); +0.10 luôn vượt 0.05
        new_p = p_val + Decimal("0.10")
        modified_value = format_like(p_text, new_p)
        mv = parse_decimal(modified_value)
        if mv is None or mv <= THRESHOLD or modified_value == p_text:
            continue

        modified_text = replace_span(text, match.start("value"), match.end("value"), modified_value)
        if modified_text == text:
            continue

        return {
            "original_value": p_text,
            "modified_value": modified_value,
            "modified_text": modified_text,
            "target_number_index": match.start("value"),
        }
    return None


def build_rows(claims: list[dict], limit_per_paper: int) -> tuple[list[dict], list[dict], dict]:
    counts_by_paper: Counter[str] = Counter()
    corrupted_rows: list[dict] = []
    label_rows: list[dict] = []

    for claim in claims:
        paper_id = claim["paper_id"]
        if counts_by_paper[paper_id] >= limit_per_paper:
            continue
        inj = choose_m4_injection(claim)
        if inj is None:
            continue

        error_id = f"{claim['claim_id']}_m4_err"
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
                "detect_mode": "M4",
            }
        )
        label_rows.append(
            {
                "error_id": error_id,
                "claim_id": claim["claim_id"],
                "paper_id": paper_id,
                "section_id": claim.get("section_id"),
                "section_title": claim.get("section_title"),
                "detect_mode": "M4",
                "error_type": ERROR_TYPE,
                "original_value": inj["original_value"],
                "modified_value": inj["modified_value"],
                "anchor": {
                    "type": "significance_claim",
                    "word": "significant",
                    "threshold": str(THRESHOLD),
                },
                "label": "inconsistent",
                "injection_rule": INJECTION_RULE,
                "target_number_index": inj["target_number_index"],
                "rule_detectable": True,
                "rule_fail_reason": None,
                "explanation": (
                    f"Raised the p-value from {inj['original_value']} to {inj['modified_value']} "
                    f"(> {THRESHOLD}) while keeping the 'significant' claim, making them inconsistent."
                ),
            }
        )
        counts_by_paper[paper_id] += 1

    summary = {
        "input_claims": len(claims),
        "corrupted_claims": len(corrupted_rows),
        "papers_with_errors": len({r["paper_id"] for r in corrupted_rows}),
        "by_rule_detectable": {"True": len(label_rows)},
        "input_file": str(DEFAULT_INPUT),
        "note": "M4 significance<->p-value mismatch; anchor = 'significant'; rule_detectable=True.",
    }
    return corrupted_rows, label_rows, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inject M4 significance/p-value mismatch errors.")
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
    print(f"Output dir:        {args.output_dir}")


if __name__ == "__main__":
    main()
