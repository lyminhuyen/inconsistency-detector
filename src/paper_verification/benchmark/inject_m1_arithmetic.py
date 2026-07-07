#!/usr/bin/env python3
"""
M1 — Arithmetic triple mismatch injection.

Inject lỗi vào MỘT số trong bộ ba số học ("from X to Y", gain/improvement of D)
sao cho D không còn khớp |Y - X|. Anchor = 2 số còn lại nằm ngay trong câu, nên
detector đối chiếu được mà KHÔNG cần bản gốc.

Pipeline anchor 5-step (xem temp/05062026/anchor_rule_spec_per_mode.md §4):
  STEP 1  tìm triple (start=X, end=Y, delta=D)
  STEP 2  verify |(Y-X)| ≈ D ở gốc -> bỏ ca không nhất quán (relative %, data bẩn)
  STEP 3  anchor = (X, Y) — 2 số còn lại
  STEP 4  inject: đổi D thành giá trị sai, GIỮ X, Y
  STEP 5  ghi label (rule_detectable=True: rule tính lại Y-X là bắt được)

Supply ~3 (hiếm) — mode minh hoạ, không phải lõi. M3 mới là lõi.

Input:
  data/paper_collection/claims/usable_claims.jsonl
Output:
  data/paper_collection/synthetic_errors/m1/corrupted_claims.jsonl
  data/paper_collection/synthetic_errors/m1/labels.jsonl
  data/paper_collection/synthetic_errors/m1/injection_summary.json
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
    HYPERPARAMETER_TERMS,
    contains_any,
    load_jsonl,
    parse_decimal,
    perturb_value,
    replace_span,
    write_jsonl,
)

DEFAULT_INPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_OUTPUT_DIR = Path("data/paper_collection/synthetic_errors/m1")

INJECTION_RULE = "m1_arithmetic_triple_mismatch"
ERROR_TYPE = "arithmetic_triple_mismatch"

_NUM = r"\d+(?:\.\d+)?"
# "from X to Y" (X, Y có thể kèm %)
FROM_TO_RE = re.compile(
    rf"from\s+(?P<start>{_NUM})\s*\\?%?\s+to\s+(?P<end>{_NUM})\s*\\?%?",
    re.IGNORECASE,
)
# "gain/improvement/increase of|by D" — D là delta được phát biểu
DELTA_WORD_RE = re.compile(
    rf"(?:gain|gains|improvement|improvements|increase|increases|increased|"
    rf"improves|improved|boost|reduction|decrease|decreased|drop|margin)\s+"
    rf"(?:of|by)\s+(?P<delta>{_NUM})\s*\\?%?",
    re.IGNORECASE,
)
# "(+D)" / "(+D%)"
DELTA_PAREN_RE = re.compile(rf"\(\s*\+\s*(?P<delta>{_NUM})\s*\\?%?\s*\)")

WINDOW = 120  # ký tự mỗi bên quanh "from X to Y" để tìm delta cùng câu


def _verify_tolerance(true_delta: Decimal) -> Decimal:
    """Dung sai khi so |Y-X| với D phát biểu (nuốt làm tròn / ~ / about)."""
    return max(Decimal("0.05"), abs(true_delta) * Decimal("0.02"))


def find_triple(text: str) -> dict | None:
    """STEP 1-3: tìm + verify triple, trả thông tin delta để inject, hoặc None."""
    for ft in FROM_TO_RE.finditer(text):
        start = parse_decimal(ft.group("start"))
        end = parse_decimal(ft.group("end"))
        if start is None or end is None or start == end:
            continue

        lo = max(0, ft.start() - WINDOW)
        hi = min(len(text), ft.end() + WINDOW)
        window = text[lo:hi]
        # bẫy: triple nằm trong ngữ cảnh hyperparam/setup -> bỏ
        if contains_any(window, HYPERPARAMETER_TERMS):
            continue

        for delta_re in (DELTA_WORD_RE, DELTA_PAREN_RE):
            m = delta_re.search(window)
            if m is None:
                continue
            delta_text = m.group("delta")
            delta = parse_decimal(delta_text)
            if delta is None or delta <= 0:
                continue

            true_delta = abs(end - start)  # D phát biểu thường là độ lớn
            # STEP 2 — verify nhất quán ở gốc; lệch (relative %, data bẩn) -> bỏ
            if abs(true_delta - delta) > _verify_tolerance(true_delta):
                continue

            return {
                "start_value": ft.group("start"),
                "end_value": ft.group("end"),
                "delta_text": delta_text,
                "delta": delta,
                "true_delta": true_delta,
                "delta_start": lo + m.start("delta"),
                "delta_end": lo + m.end("delta"),
            }
    return None


def choose_m1_injection(claim: dict) -> dict | None:
    text = claim["claim_text"]
    triple = find_triple(text)
    if triple is None:
        return None

    # STEP 4 — đổi D thành giá trị sai (giữ X, Y), scale theo thang số qua perturb_value
    # (tránh "+5" cố định phá thang nhỏ; khớp ví dụ spec 13->18 và 0.09->0.14).
    modified_value = perturb_value(triple["delta_text"], INJECTION_RULE)
    if modified_value is None:
        return None
    mv = parse_decimal(modified_value)
    # D mới không được vô tình vẫn khớp |Y-X| (nếu khớp thì hoá ra "đúng", mất lỗi)
    if mv is not None and abs(mv - triple["true_delta"]) <= _verify_tolerance(triple["true_delta"]):
        modified_value = perturb_value(modified_value, INJECTION_RULE) or modified_value
    if modified_value == triple["delta_text"]:
        return None

    modified_text = replace_span(text, triple["delta_start"], triple["delta_end"], modified_value)
    if modified_text == text:
        return None

    return {
        "original_value": triple["delta_text"],
        "modified_value": modified_value,
        "modified_text": modified_text,
        "target_number_index": triple["delta_start"],
        "anchor_start": triple["start_value"],
        "anchor_end": triple["end_value"],
    }


def build_rows(claims: list[dict], limit_per_paper: int) -> tuple[list[dict], list[dict], dict]:
    counts_by_paper: Counter[str] = Counter()
    corrupted_rows: list[dict] = []
    label_rows: list[dict] = []

    for claim in claims:
        paper_id = claim["paper_id"]
        if counts_by_paper[paper_id] >= limit_per_paper:
            continue
        inj = choose_m1_injection(claim)
        if inj is None:
            continue

        error_id = f"{claim['claim_id']}_m1_err"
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
                "detect_mode": "M1",
            }
        )
        label_rows.append(
            {
                "error_id": error_id,
                "claim_id": claim["claim_id"],
                "paper_id": paper_id,
                "section_id": claim.get("section_id"),
                "section_title": claim.get("section_title"),
                "detect_mode": "M1",
                "error_type": ERROR_TYPE,
                "original_value": inj["original_value"],
                "modified_value": inj["modified_value"],
                "anchor": {
                    "type": "arithmetic_triple",
                    "start": inj["anchor_start"],
                    "end": inj["anchor_end"],
                    "stated_delta": inj["original_value"],
                },
                "label": "inconsistent",
                "injection_rule": INJECTION_RULE,
                "target_number_index": inj["target_number_index"],
                "rule_detectable": True,
                "rule_fail_reason": None,
                "explanation": (
                    f"Changed the stated delta from {inj['original_value']} to "
                    f"{inj['modified_value']} while the endpoints "
                    f"({inj['anchor_start']} -> {inj['anchor_end']}) were left unchanged, "
                    f"so it no longer matches their difference."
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
        "note": "M1 arithmetic triple mismatch; anchor = 2 endpoints; rule_detectable=True.",
    }
    return corrupted_rows, label_rows, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inject M1 arithmetic triple mismatch errors.")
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
    print(f"Papers w/ errors:  {summary['papers_with_errors']}")
    print(f"Output dir:        {args.output_dir}")


if __name__ == "__main__":
    main()
