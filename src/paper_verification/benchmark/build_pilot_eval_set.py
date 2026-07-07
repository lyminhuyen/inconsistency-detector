#!/usr/bin/env python3
"""Build a small mixed evaluation set for detector pilots.

The detector input file intentionally excludes oracle fields such as
`original_text` and `original_value`. Gold labels are written separately.

Run from repository root:

    python3 src/paper_verification/benchmark/build_pilot_eval_set.py

Outputs:
    data/paper_collection/evaluation/pilot_eval_set.jsonl
    data/paper_collection/evaluation/pilot_eval_labels.jsonl
    data/paper_collection/evaluation/pilot_eval_summary.md
"""

from __future__ import annotations

import collections
import json
import random
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[3]
COLLECTION = ROOT / "data" / "paper_collection"
SYN = COLLECTION / "synthetic_errors"
CLAIMS = COLLECTION / "claims"
OUT = COLLECTION / "evaluation"
MODES = ("m1", "m2", "m3", "m4")
SEED = 20260610


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def load_mode(mode: str) -> list[dict]:
    labels = {row["error_id"]: row for row in read_jsonl(SYN / mode / "labels.jsonl")}
    corrupted = read_jsonl(SYN / mode / "corrupted_claims.jsonl")
    rows = []
    for item in corrupted:
        label = labels[item["error_id"]]
        merged = {**item, "_label": label}
        rows.append(merged)
    return rows


def sample_rows(rows: list[dict], n: int, rng: random.Random) -> list[dict]:
    rows = sorted(rows, key=lambda row: row.get("error_id") or row.get("claim_id"))
    if len(rows) <= n:
        return rows
    return rng.sample(rows, n)


def expected_rule_for_positive(row: dict) -> str:
    mode = row["detect_mode"]
    subtype = row.get("_label", {}).get("m3_subtype")
    if mode == "M1":
        return "R3_improvement_arithmetic"
    if mode == "M2":
        return "R1_numeric_range_bound"
    if mode == "M3" and subtype == "direct":
        return "R8_text_table_numeric_mismatch"
    if mode == "M3" and subtype == "aggregate":
        return "LLM_or_hybrid_semantic_reasoning"
    if mode == "M4":
        return "R6_significance_pvalue"
    return "unknown"


def truncate_tables(tables: list[dict], max_chars: int = 2200) -> list[dict]:
    cleaned = []
    for table in tables or []:
        text = table.get("table_text") or ""
        cleaned.append(
            {
                "table_id": table.get("table_id"),
                "label": table.get("label"),
                "caption": table.get("caption"),
                "table_text": text[:max_chars],
                "table_text_truncated": len(text) > max_chars,
            }
        )
    return cleaned


def positive_input(row: dict, sample_id: str) -> dict:
    label = row["_label"]
    return {
        "sample_id": sample_id,
        "claim_id": row["claim_id"],
        "paper_id": row["paper_id"],
        "section_id": row.get("section_id"),
        "section_title": row.get("section_title"),
        "claim_text": row["modified_text"],
        "values": row.get("values"),
        "source": row.get("source"),
        "referenced_labels": row.get("referenced_labels"),
        "evidence_table_ids": row.get("evidence_table_ids", []),
        "evidence_tables": truncate_tables(row.get("evidence_tables", [])),
        "benchmark_group": label["detect_mode"],
        "benchmark_subgroup": label.get("m3_subtype") or label.get("anchor", {}).get("kind"),
        "expected_detector_family": expected_rule_for_positive(row),
    }


def positive_label(row: dict, sample_id: str) -> dict:
    label = row["_label"]
    return {
        "sample_id": sample_id,
        "claim_id": row["claim_id"],
        "paper_id": row["paper_id"],
        "label": "inconsistent",
        "is_inconsistent": True,
        "source_error_id": row["error_id"],
        "injection_mode": label["detect_mode"],
        "injection_rule": label.get("injection_rule"),
        "error_type": label.get("error_type"),
        "rule_detectable": label.get("rule_detectable"),
        "rule_fail_reason": label.get("rule_fail_reason"),
        "m3_subtype": label.get("m3_subtype"),
        "suspect_label": label.get("suspect_label", False),
        "modified_value": label.get("modified_value"),
        "expected_detector_family": expected_rule_for_positive(row),
    }


def classify_negative_bucket(row: dict) -> str:
    text = row.get("claim_text", "").lower()
    values = row.get("values") or []
    has_table = bool(row.get("evidence_table_ids") or row.get("evidence_tables"))
    has_percent = "%" in text or any("%" in str(v) for v in values)
    metric_words = ("accuracy", "precision", "recall", "f1", "auc", "score", "rate")
    significance_words = ("significant", "p <", "p<", "p =", "p=")
    if has_table:
        return "table_linked_clean"
    if has_percent or any(word in text for word in metric_words):
        return "metric_or_percentage_clean"
    if any(word in text for word in significance_words):
        return "significance_clean"
    return "general_numeric_clean"


def negative_input(row: dict, sample_id: str, bucket: str) -> dict:
    return {
        "sample_id": sample_id,
        "claim_id": row["claim_id"],
        "paper_id": row["paper_id"],
        "section_id": row.get("section_id"),
        "section_title": row.get("section_title"),
        "claim_text": row["claim_text"],
        "values": row.get("values"),
        "source": row.get("source"),
        "referenced_labels": row.get("referenced_labels"),
        "evidence_table_ids": row.get("evidence_table_ids", []),
        "evidence_tables": truncate_tables(row.get("evidence_tables", [])),
        "benchmark_group": "NEG",
        "benchmark_subgroup": bucket,
        "expected_detector_family": "none_clean_claim",
    }


def negative_label(row: dict, sample_id: str, bucket: str) -> dict:
    return {
        "sample_id": sample_id,
        "claim_id": row["claim_id"],
        "paper_id": row["paper_id"],
        "label": "consistent",
        "is_inconsistent": False,
        "negative_bucket": bucket,
        "error_type": None,
        "rule_detectable": None,
        "expected_detector_family": "none_clean_claim",
    }


def build_positive_rows(rng: random.Random) -> list[dict]:
    m1 = load_mode("m1")
    m2 = load_mode("m2")
    m3 = load_mode("m3")
    m4 = load_mode("m4")

    m2_percentage = [row for row in m2 if row["_label"].get("anchor", {}).get("kind") == "percentage"]
    m2_metric = [row for row in m2 if row["_label"].get("anchor", {}).get("kind") == "metric_unit"]
    m3_direct = [
        row
        for row in m3
        if row["_label"].get("m3_subtype") == "direct" and not row["_label"].get("suspect_label")
    ]
    m3_aggregate_clean = [
        row
        for row in m3
        if row["_label"].get("m3_subtype") == "aggregate" and not row["_label"].get("suspect_label")
    ]

    positives = []
    positives.extend(sorted(m1, key=lambda row: row["error_id"]))
    positives.extend(sample_rows(m2_percentage, 25, rng))
    positives.extend(sample_rows(m2_metric, 25, rng))
    positives.extend(sample_rows(m3_direct, 29, rng))
    positives.extend(sample_rows(m3_aggregate_clean, 21, rng))
    positives.extend(sorted(m4, key=lambda row: row["error_id"]))
    return positives


def build_negative_rows(rng: random.Random, injected_claim_ids: set[str]) -> list[tuple[dict, str]]:
    usable = [
        row
        for row in read_jsonl(CLAIMS / "usable_claims.jsonl")
        if row["claim_id"] not in injected_claim_ids
    ]
    by_bucket: dict[str, list[dict]] = collections.defaultdict(list)
    for row in usable:
        by_bucket[classify_negative_bucket(row)].append(row)

    plan = {
        "table_linked_clean": 35,
        "metric_or_percentage_clean": 35,
        "significance_clean": 10,
        "general_numeric_clean": 20,
    }
    selected: list[tuple[dict, str]] = []
    selected_ids: set[str] = set()

    for bucket, target in plan.items():
        rows = [row for row in by_bucket.get(bucket, []) if row["claim_id"] not in selected_ids]
        for row in sample_rows(rows, target, rng):
            selected.append((row, bucket))
            selected_ids.add(row["claim_id"])

    # If a bucket is sparse, backfill from any remaining usable claim.
    if len(selected) < sum(plan.values()):
        remaining = [row for row in usable if row["claim_id"] not in selected_ids]
        for row in sample_rows(remaining, sum(plan.values()) - len(selected), rng):
            bucket = classify_negative_bucket(row)
            selected.append((row, bucket))
            selected_ids.add(row["claim_id"])

    return selected


def summarize(labels: list[dict]) -> str:
    total = len(labels)
    positives = [row for row in labels if row["is_inconsistent"]]
    negatives = [row for row in labels if not row["is_inconsistent"]]
    by_group = collections.Counter(row.get("injection_mode") or row.get("negative_bucket") for row in labels)
    by_family = collections.Counter(row["expected_detector_family"] for row in labels)
    m3_subtype = collections.Counter(row.get("m3_subtype") for row in positives if row.get("injection_mode") == "M3")
    lines = [
        "# Pilot Evaluation Set Summary",
        "",
        "Generated by `src/paper_verification/benchmark/build_pilot_eval_set.py`.",
        "",
        "## Files",
        "",
        "- Detector inputs: `data/paper_collection/evaluation/pilot_eval_set.jsonl`",
        "- Gold labels: `data/paper_collection/evaluation/pilot_eval_labels.jsonl`",
        "",
        "The detector input file intentionally excludes `original_text` and `original_value` to avoid oracle-style detection.",
        "",
        "## Counts",
        "",
        f"- Total samples: {total}",
        f"- Positive inconsistent samples: {len(positives)}",
        f"- Negative clean samples: {len(negatives)}",
        "",
        "## Samples by Benchmark Group",
        "",
        "| Group | Samples |",
        "|---|---:|",
    ]
    for group, count in sorted(by_group.items()):
        lines.append(f"| {group} | {count} |")

    lines.extend(
        [
            "",
            "## Samples by Expected Detector Family",
            "",
            "| Expected detector family | Samples |",
            "|---|---:|",
        ]
    )
    for family, count in sorted(by_family.items()):
        lines.append(f"| {family} | {count} |")

    if m3_subtype:
        lines.extend(["", "## M3 Positive Breakdown", "", "| M3 subtype | Samples |", "|---|---:|"])
        for subtype, count in sorted(m3_subtype.items()):
            lines.append(f"| {subtype} | {count} |")

    lines.extend(
        [
            "",
            "## Intended Use",
            "",
            "Use this set for a first detector pilot, not as the final benchmark result.",
            "Report results by both `benchmark_group` and detector family.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    rng = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    all_labels = []
    for mode in MODES:
        all_labels.extend(read_jsonl(SYN / mode / "labels.jsonl"))
    injected_claim_ids = {row["claim_id"] for row in all_labels}

    inputs = []
    labels = []

    positives = build_positive_rows(rng)
    positives = sorted(positives, key=lambda row: (row["detect_mode"], row["error_id"]))
    for idx, row in enumerate(positives, start=1):
        sample_id = f"pilot_pos_{idx:04d}"
        inputs.append(positive_input(row, sample_id))
        labels.append(positive_label(row, sample_id))

    negatives = build_negative_rows(rng, injected_claim_ids)
    negatives = sorted(negatives, key=lambda pair: (pair[1], pair[0]["claim_id"]))
    for idx, (row, bucket) in enumerate(negatives, start=1):
        sample_id = f"pilot_neg_{idx:04d}"
        inputs.append(negative_input(row, sample_id, bucket))
        labels.append(negative_label(row, sample_id, bucket))

    # Shuffle final order deterministically so detectors cannot rely on grouping.
    paired = list(zip(inputs, labels))
    rng.shuffle(paired)
    inputs = [item[0] for item in paired]
    labels = [item[1] for item in paired]

    write_jsonl(OUT / "pilot_eval_set.jsonl", inputs)
    write_jsonl(OUT / "pilot_eval_labels.jsonl", labels)
    (OUT / "pilot_eval_summary.md").write_text(summarize(labels), encoding="utf-8")

    print(f"Wrote {len(inputs)} detector inputs")
    print(f"Wrote {len(labels)} gold labels")
    print(f"Output directory: {OUT}")


if __name__ == "__main__":
    main()
