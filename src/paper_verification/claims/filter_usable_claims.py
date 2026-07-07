#!/usr/bin/env python3
"""
Filter extracted numerical claims into injection-usable and rejected sets.

This is a quality gate between claim extraction and synthetic error injection.
It does not modify the extracted claims. It only adds a conservative decision
about whether a claim is clean enough for early synthetic data generation.

Input:
  data/paper_collection/claims/numerical_claims.jsonl

Output:
  data/paper_collection/claims/usable_claims.jsonl
  data/paper_collection/claims/rejected_claims.jsonl
  data/paper_collection/evaluation/claim_quality_report.md
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


DEFAULT_INPUT = Path("data/paper_collection/claims/numerical_claims.jsonl")
DEFAULT_USABLE_OUTPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_REJECTED_OUTPUT = Path("data/paper_collection/claims/rejected_claims.jsonl")
DEFAULT_REPORT = Path("data/paper_collection/evaluation/claim_quality_report.md")

MIN_PARAGRAPH_CHARS = 80
MIN_TABLE_CHARS = 40
MAX_VALUES = 8

METRIC_KEYWORDS = {
    "accuracy",
    "acc",
    "f1",
    "auc",
    "roc",
    "bleu",
    "rouge",
    "map",
    "precision",
    "recall",
    "score",
    "performance",
    "error",
    "loss",
    "rate",
    "significant",
    "p-value",
    "p value",
    "baseline",
    "outperform",
    "improve",
    "increase",
    "decrease",
    "higher",
    "lower",
    "best",
    "worst",
    "gain",
}

MODEL_VERSION_RE = re.compile(
    r"\b(?:gpt|llama|qwen|phi|mistral|bert|roberta|t5|bart|vit|yolo|clip|dino|"
    r"resnet|codellama|deepseek)[A-Za-z0-9_.-]*(?:[- ]?\d+(?:\.\d+)?){1,3}\s*[bBmM]?\b"
)


def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def has_keyword(text: str, keyword: str) -> bool:
    if re.fullmatch(r"[a-z0-9]+", keyword):
        return re.search(rf"\b{re.escape(keyword)}\b", text, flags=re.IGNORECASE) is not None
    return keyword.lower() in text.lower()


def has_metric_keyword(text: str) -> bool:
    return any(has_keyword(text, keyword) for keyword in METRIC_KEYWORDS)


def has_blank_reference(text: str) -> bool:
    return bool(re.search(r"\b(?:Table|Figure|Fig\.|Tab\.)\s*,", text))


def is_dangling_fragment(text: str) -> bool:
    stripped = text.strip()
    if stripped.endswith(("=", "(", ":", ";")):
        return True
    return bool(re.search(r"\b(key observations|main results|following settings):\s*$", stripped, re.I))


def has_model_version_noise(text: str) -> bool:
    return MODEL_VERSION_RE.search(text) is not None


def is_structural_only(values: list[str], text: str) -> bool:
    lowered = text.lower()
    if has_metric_keyword(text):
        return False
    structural_hits = 0
    for value in values:
        cleaned = value.replace(",", "").strip()
        if cleaned.isdigit() and int(cleaned) <= 30:
            structural_hits += 1
    return bool(values) and structural_hits == len(values) and any(
        word in lowered for word in ["section", "figure", "fig.", "table", "appendix"]
    )


def quality_flags(row: dict) -> list[str]:
    text = normalize_text(row.get("claim_text", ""))
    values = row.get("values") or []
    source = row.get("source", "")
    min_chars = MIN_TABLE_CHARS if source == "latex_table_results_section" else MIN_PARAGRAPH_CHARS
    flags: list[str] = []

    if not values:
        flags.append("no_values")
    if len(values) > MAX_VALUES:
        flags.append("too_many_values")
    if len(text) < min_chars:
        flags.append("too_short")
    if has_blank_reference(text):
        flags.append("blank_table_or_figure_ref")
    if is_dangling_fragment(text):
        flags.append("dangling_fragment")
    if has_model_version_noise(text):
        flags.append("model_version_noise")
    if not has_metric_keyword(text):
        flags.append("no_metric_keyword")
    if is_structural_only(values, text):
        flags.append("structural_numbers_only")

    return flags


def is_usable(flags: list[str]) -> bool:
    hard_reject = {
        "no_values",
        "too_many_values",
        "too_short",
        "blank_table_or_figure_ref",
        "dangling_fragment",
        "no_metric_keyword",
        "structural_numbers_only",
    }
    return not any(flag in hard_reject for flag in flags)


def with_quality_decision(row: dict) -> dict:
    flags = quality_flags(row)
    decision = "usable" if is_usable(flags) else "rejected"
    enriched = dict(row)
    enriched["quality_decision"] = decision
    enriched["quality_flags"] = flags
    return enriched


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(lines)


def short(text: str, limit: int = 180) -> str:
    text = normalize_text(text)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def build_report(usable_rows: list[dict], rejected_rows: list[dict], all_rows: list[dict]) -> str:
    flag_counts = Counter(flag for row in rejected_rows for flag in row["quality_flags"])
    source_counts = Counter(row.get("source") for row in all_rows)
    usable_source_counts = Counter(row.get("source") for row in usable_rows)
    paper_count = len({row["paper_id"] for row in all_rows})
    usable_paper_count = len({row["paper_id"] for row in usable_rows})
    linked_rows = [row for row in all_rows if row.get("evidence_table_ids")]
    usable_linked_rows = [row for row in usable_rows if row.get("evidence_table_ids")]

    lines = [
        "# Claim Quality Report",
        "",
        "Scope: lọc `numerical_claims.jsonl` để chọn claim đủ sạch cho bước inject synthetic error giai đoạn đầu.",
        "",
        "## Summary",
        "",
        markdown_table(
            ["Metric", "Value"],
            [
                ["input_claims", len(all_rows)],
                ["usable_claims", len(usable_rows)],
                ["rejected_claims", len(rejected_rows)],
                ["input_papers", paper_count],
                ["papers_with_usable_claims", usable_paper_count],
                ["claims_with_linked_tables", len(linked_rows)],
                ["usable_claims_with_linked_tables", len(usable_linked_rows)],
                ["papers_with_usable_linked_tables", len({row["paper_id"] for row in usable_linked_rows})],
            ],
        ),
        "",
        "## Source Distribution",
        "",
        markdown_table(
            ["Source", "Input claims", "Usable claims"],
            [[source, source_counts[source], usable_source_counts[source]] for source in sorted(source_counts)],
        ),
        "",
        "## Rejection Reasons",
        "",
        markdown_table(
            ["Flag", "Rejected claims"],
            [[flag, flag_counts[flag]] for flag in sorted(flag_counts)],
        ),
        "",
        "## Example Usable Claims",
        "",
    ]

    for row in usable_rows[:10]:
        lines.append(
            f"- `{row['claim_id']}` | paper `{row['paper_id']}` | "
            f"values={row.get('values', [])[:8]}"
        )
        lines.append(f"  - {short(row.get('claim_text', ''))}")

    lines.extend(["", "## Example Rejected Claims", ""])
    for row in rejected_rows[:15]:
        lines.append(
            f"- `{row['claim_id']}` | flags={row['quality_flags']} | "
            f"values={row.get('values', [])[:8]}"
        )
        lines.append(f"  - {short(row.get('claim_text', ''))}")

    lines.extend(
        [
            "",
            "## Notes",
            "",
            f"- `too_many_values` nghĩa là claim có hơn {MAX_VALUES} số, tạm skip để tránh inject vào claim quá rối.",
            "- `model_version_noise` hiện chỉ là flag mềm: claim vẫn có thể usable nếu không dính lỗi hard reject khác.",
            "- File này chỉ lọc claim cho injection phase đầu, không xóa dữ liệu gốc.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Filter extracted claims for injection usability.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--usable-output", type=Path, default=DEFAULT_USABLE_OUTPUT)
    parser.add_argument("--rejected-output", type=Path, default=DEFAULT_REJECTED_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [with_quality_decision(row) for row in load_jsonl(args.input)]
    usable_rows = [row for row in rows if row["quality_decision"] == "usable"]
    rejected_rows = [row for row in rows if row["quality_decision"] == "rejected"]

    write_jsonl(args.usable_output, usable_rows)
    write_jsonl(args.rejected_output, rejected_rows)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(build_report(usable_rows, rejected_rows, rows), encoding="utf-8")

    print(f"Input claims: {len(rows)}")
    print(f"Usable claims: {len(usable_rows)} -> {args.usable_output}")
    print(f"Rejected claims: {len(rejected_rows)} -> {args.rejected_output}")
    print(f"Wrote report to {args.report}")


if __name__ == "__main__":
    main()
