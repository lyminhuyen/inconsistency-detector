#!/usr/bin/env python3
"""Evaluate pilot detector predictions against mixed positive/negative labels."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path


DEFAULT_LABELS = Path("data/paper_collection/evaluation/pilot_eval_labels.jsonl")
DEFAULT_PREDICTIONS = Path("data/paper_collection/predictions/rule_pilot_predictions.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/evaluation/rule_pilot_evaluation.json")
DEFAULT_REPORT = Path("data/paper_collection/evaluation/rule_pilot_evaluation.md")


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def evaluate(labels: list[dict], predictions: list[dict], matched_only: bool = False) -> dict:
    pred_by_id = {row["sample_id"]: row for row in predictions}
    rows = []
    missing = 0
    counts = collections.Counter()
    by_group: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    by_family: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    for label in labels:
        prediction = pred_by_id.get(label["sample_id"])
        if matched_only and prediction is None:
            continue
        if prediction is None:
            missing += 1
            detected = False
        else:
            detected = bool(prediction.get("detected"))

        gold_positive = bool(label["is_inconsistent"])
        if gold_positive and detected:
            outcome = "TP"
        elif not gold_positive and detected:
            outcome = "FP"
        elif gold_positive and not detected:
            outcome = "FN"
        else:
            outcome = "TN"

        counts[outcome] += 1
        group = label.get("injection_mode") or label.get("negative_bucket") or "unknown"
        family = label.get("expected_detector_family") or "unknown"
        by_group[group][outcome] += 1
        by_family[family][outcome] += 1

        predicted_type = prediction.get("predicted_error_type") if prediction else None
        type_correct = (
            gold_positive
            and detected
            and predicted_type is not None
            and predicted_type == label.get("error_type")
        )
        rows.append(
            {
                "sample_id": label["sample_id"],
                "claim_id": label["claim_id"],
                "paper_id": label["paper_id"],
                "group": group,
                "expected_detector_family": family,
                "gold_label": label["label"],
                "detected": detected,
                "outcome": outcome,
                "gold_error_type": label.get("error_type"),
                "predicted_error_type": predicted_type,
                "type_correct": type_correct,
                "confidence": prediction.get("confidence") if prediction else None,
                "findings": prediction.get("findings", []) if prediction else [],
            }
        )

    summary = {
        "total_labels": len(labels),
        "evaluated_labels": len(rows),
        "total_predictions": len(predictions),
        "missing_predictions": missing,
        "tp": counts["TP"],
        "fp": counts["FP"],
        "fn": counts["FN"],
        "tn": counts["TN"],
        **prf(counts["TP"], counts["FP"], counts["FN"]),
    }

    def summarize(counter: collections.Counter) -> dict:
        out = {
            "tp": counter["TP"],
            "fp": counter["FP"],
            "fn": counter["FN"],
            "tn": counter["TN"],
        }
        out.update(prf(counter["TP"], counter["FP"], counter["FN"]))
        return out

    return {
        "summary": summary,
        "by_group": {key: summarize(value) for key, value in sorted(by_group.items())},
        "by_expected_detector_family": {
            key: summarize(value) for key, value in sorted(by_family.items())
        },
        "rows": rows,
    }


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def write_report(result: dict, path: Path, detector_name: str, matched_only: bool = False) -> None:
    lines = [
        "# Pilot Detector Evaluation",
        "",
        f"Detector: `{detector_name}`",
        "",
        "## Overall",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    summary = result["summary"]
    for key in [
        "total_labels",
        "evaluated_labels",
        "total_predictions",
        "missing_predictions",
        "tp",
        "fp",
        "fn",
        "tn",
    ]:
        lines.append(f"| {key} | {summary[key]} |")
    lines.append(f"| precision | {pct(summary['precision'])} |")
    lines.append(f"| recall | {pct(summary['recall'])} |")
    lines.append(f"| f1 | {pct(summary['f1'])} |")

    lines.extend(["", "## By Benchmark Group", "", "| Group | TP | FP | FN | TN | P | R | F1 |", "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for group, row in result["by_group"].items():
        lines.append(
            f"| {group} | {row['tp']} | {row['fp']} | {row['fn']} | {row['tn']} | "
            f"{pct(row['precision'])} | {pct(row['recall'])} | {pct(row['f1'])} |"
        )

    lines.extend(
        [
            "",
            "## By Expected Detector Family",
            "",
            "| Family | TP | FP | FN | TN | P | R | F1 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for family, row in result["by_expected_detector_family"].items():
        lines.append(
            f"| {family} | {row['tp']} | {row['fp']} | {row['fn']} | {row['tn']} | "
            f"{pct(row['precision'])} | {pct(row['recall'])} | {pct(row['f1'])} |"
        )

    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- The detector input file excludes oracle fields such as `original_text` and `original_value`.",
            "- Positives and negatives are evaluated from the same pilot benchmark label file.",
        ]
    )
    if matched_only:
        lines.append("- This report uses `--matched-only`, so only samples with predictions are included in metric calculations.")
    if detector_name.startswith("rule_"):
        lines.extend(
            [
                "- Rule MVP implements R1 numeric range/bound, R6 significance/p-value, and R3 arithmetic.",
                "- R8 text-table matching is not implemented yet, so M3 direct/aggregate recall is expected to be low.",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate pilot detector predictions.")
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--predictions", type=Path, default=DEFAULT_PREDICTIONS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--detector-name", default="rule_based_pilot_v1")
    parser.add_argument(
        "--matched-only",
        action="store_true",
        help="Evaluate only labels that have a matching prediction. Useful for LLM subsets.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    labels = load_jsonl(args.labels)
    predictions = load_jsonl(args.predictions)
    result = evaluate(labels, predictions, matched_only=args.matched_only)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(result, args.report, args.detector_name, matched_only=args.matched_only)
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print(f"Wrote {args.output}")
    print(f"Wrote {args.report}")


if __name__ == "__main__":
    main()
