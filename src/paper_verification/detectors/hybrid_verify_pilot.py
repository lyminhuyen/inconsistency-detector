#!/usr/bin/env python3
"""V3 hybrid verifier for the pilot benchmark.

This is a rule-first ensemble:

1. If the V0 rule detector fires, use the rule prediction.
2. Otherwise, if the V2 grounded verifier fires, use the grounded prediction.
3. Otherwise, predict no inconsistency.

The script merges prediction artifacts only. It does not read gold labels,
original text, or original values.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path


DEFAULT_RULE_PREDICTIONS = Path("data/paper_collection/predictions/rule_pilot_predictions.jsonl")
DEFAULT_GROUNDED_PREDICTIONS = Path("data/paper_collection/predictions/grounded_v2_pilot_predictions.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/predictions/hybrid_v3_pilot_predictions.jsonl")


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def merge_prediction(rule_pred: dict, grounded_pred: dict | None) -> dict:
    grounded_pred = grounded_pred or {}
    rule_detected = bool(rule_pred.get("detected"))
    grounded_detected = bool(grounded_pred.get("detected"))

    if rule_detected:
        chosen = rule_pred
        source = "rule"
    elif grounded_detected:
        chosen = grounded_pred
        source = "grounded"
    else:
        chosen = rule_pred
        source = "none"

    findings = []
    if rule_pred.get("findings"):
        findings.extend({**finding, "source_detector": "rule"} for finding in rule_pred.get("findings", []))
    if grounded_pred.get("findings"):
        findings.extend(
            {**finding, "source_detector": "grounded"} for finding in grounded_pred.get("findings", [])
        )

    if source == "none":
        findings = []

    return {
        "sample_id": rule_pred["sample_id"],
        "claim_id": rule_pred.get("claim_id") or grounded_pred.get("claim_id"),
        "paper_id": rule_pred.get("paper_id") or grounded_pred.get("paper_id"),
        "detector": "hybrid_v3_rule_first_grounded",
        "detected": bool(chosen.get("detected")),
        "predicted_error_type": chosen.get("predicted_error_type") if chosen.get("detected") else None,
        "confidence": chosen.get("confidence", 0.0) if chosen.get("detected") else 0.0,
        "decision_source": source,
        "component_detected": {
            "rule": rule_detected,
            "grounded": grounded_detected,
        },
        "component_confidence": {
            "rule": rule_pred.get("confidence", 0.0),
            "grounded": grounded_pred.get("confidence", 0.0),
        },
        "rules_run": {
            "rule": rule_pred.get("rules_run", []),
            "grounded": grounded_pred.get("rules_run", []),
        },
        "grounding_status": grounded_pred.get("grounding_status"),
        "evidence_quality": grounded_pred.get("evidence_quality", []),
        "verification_need": grounded_pred.get("verification_need", []),
        "findings": findings,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge V0 rule and V2 grounded predictions into V3 hybrid.")
    parser.add_argument("--rule-predictions", type=Path, default=DEFAULT_RULE_PREDICTIONS)
    parser.add_argument("--grounded-predictions", type=Path, default=DEFAULT_GROUNDED_PREDICTIONS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rule_rows = load_jsonl(args.rule_predictions)
    grounded_by_id = {row["sample_id"]: row for row in load_jsonl(args.grounded_predictions)}

    predictions = [merge_prediction(row, grounded_by_id.get(row["sample_id"])) for row in rule_rows]
    write_jsonl(args.output, predictions)

    detected = sum(1 for row in predictions if row["detected"])
    by_source: dict[str, int] = {}
    for row in predictions:
        by_source[row["decision_source"]] = by_source.get(row["decision_source"], 0) + 1

    print(f"Wrote {len(predictions)} hybrid predictions to {args.output}")
    print(f"Detected: {detected}/{len(predictions)}")
    print(f"Decision sources: {dict(sorted(by_source.items()))}")


if __name__ == "__main__":
    main()
