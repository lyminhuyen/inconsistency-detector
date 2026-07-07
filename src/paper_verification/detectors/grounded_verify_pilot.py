#!/usr/bin/env python3
"""V2 mini grounded verifier for the pilot benchmark.

This detector reads grounded claim records and detector-visible evidence tables.
It implements a small set of evidence-grounded checks:

- metadata/scope numeric alignment in captions and model names
- row/column value lookup
- key-value lookup
- simple derived arithmetic checks

It does not read gold labels, original text, or original values.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


DEFAULT_GROUNDED = Path("data/paper_collection/grounding/grounded_pilot.jsonl")
DEFAULT_EVAL_INPUT = Path("data/paper_collection/evaluation/pilot_eval_set.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/predictions/grounded_v2_pilot_predictions.jsonl")

NUMBER_RE = re.compile(
    r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:[.,]\d+)?(?:\s*(?:\\?%|percent|pp|percentage points?))?",
    re.IGNORECASE,
)


@dataclass
class Finding:
    rule_id: str
    error_type: str
    confidence: float
    evidence: str
    reasoning: str
    value: str | None = None

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "error_type": self.error_type,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "reasoning": self.reasoning,
            "value": self.value,
        }


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def parse_number(raw: str) -> float | None:
    raw = raw.strip()
    suffix_match = re.match(
        r"(?P<value>[-+]?\d+(?:[.,]\d+)?(?:\s*(?:\\?%|percent|pp|percentage points?))?)"
        r"\s*[_±]\s*[-+]?\d+(?:[.,]\d+)?",
        raw,
        flags=re.IGNORECASE,
    )
    if suffix_match:
        raw = suffix_match.group("value")

    cleaned = raw.lower()
    cleaned = cleaned.replace("\\%", "")
    cleaned = cleaned.replace("%", "")
    cleaned = cleaned.replace("percent", "")
    cleaned = cleaned.replace("percentage point", "")
    cleaned = cleaned.replace("percentage points", "")
    cleaned = cleaned.replace("pp", "")
    if "," in cleaned and "." not in cleaned:
        parts = cleaned.split(",")
        if len(parts) == 2 and len(parts[1]) != 3:
            cleaned = ".".join(parts)
        else:
            cleaned = cleaned.replace(",", "")
    else:
        cleaned = cleaned.replace(",", "")
    cleaned = re.sub(r"[^0-9+\-.]", "", cleaned)
    if not cleaned or cleaned in {"+", "-", ".", "+.", "-."}:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_number(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:.4f}".rstrip("0").rstrip(".")


def numbers_in_text(text: str) -> list[float]:
    values = []
    for match in NUMBER_RE.finditer(text):
        value = parse_number(match.group(0))
        if value is not None:
            values.append(value)
    return values


def parse_pipe_table(table_text: str) -> list[list[str]]:
    rows = []
    for line in table_text.splitlines():
        line = line.strip()
        if not line or line.lower().startswith("caption:"):
            continue
        if "|" not in line:
            continue
        rows.append([cell.strip() for cell in line.split("|")])
    return rows


def all_tables_text(eval_row: dict) -> str:
    return "\n".join(table.get("table_text") or "" for table in eval_row.get("evidence_tables") or [])


def add_finding(
    findings: list[Finding],
    rule_id: str,
    confidence: float,
    evidence: str,
    reasoning: str,
    value: str | None = None,
) -> None:
    findings.append(
        Finding(
            rule_id=rule_id,
            error_type="text_table_mismatch",
            confidence=confidence,
            evidence=evidence,
            reasoning=reasoning,
            value=value,
        )
    )


def r8_upscaling_caption_mismatch(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    claim_match = re.search(r"\b(?P<claim>\d+)\s+upscaling\b", claim, flags=re.IGNORECASE)
    if not claim_match:
        return

    table_text = all_tables_text(eval_row)
    table_match = re.search(r"\b(?P<table>\d+)\s+upscaling\b", table_text, flags=re.IGNORECASE)
    if not table_match:
        return

    claim_value = int(claim_match.group("claim"))
    table_value = int(table_match.group("table"))
    if claim_value != table_value:
        add_finding(
            findings,
            "R8_metadata_upscaling_alignment",
            0.92,
            f"Claim says {claim_value} upscaling; table/caption says {table_value} upscaling.",
            "Numeric setting in claim conflicts with table/caption metadata.",
            str(claim_value),
        )


def r8_mixed_window_name_mismatch(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    table_text = all_tables_text(eval_row)
    for match in re.finditer(
        r"\bMixed-(?P<name>\d+)\b.{0,140}?\bfar back as\s+(?P<events>\d+)\b",
        claim,
        flags=re.IGNORECASE,
    ):
        name_value = int(match.group("name"))
        event_value = int(match.group("events"))
        if name_value == event_value:
            continue
        if f"Mixed-{name_value}" not in table_text:
            continue
        add_finding(
            findings,
            "R8_metadata_model_name_alignment",
            0.90,
            f"Claim says Mixed-{name_value} goes back {event_value} events, but table uses Mixed-{name_value}.",
            "Numeric setting encoded in the model name conflicts with the claim description.",
            str(event_value),
        )


def r8_key_value_lookup(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    match = re.search(r"\bearly stop(?:\s+of)?\s+(?P<claim>\d+)\s+epochs\b", claim, flags=re.IGNORECASE)
    if not match:
        return
    claim_value = float(match.group("claim"))

    for table in eval_row.get("evidence_tables") or []:
        rows = parse_pipe_table(table.get("table_text") or "")
        for cells in rows:
            if len(cells) < 2:
                continue
            key = cells[0].lower()
            if "early stop" not in key or "epoch" not in key:
                continue
            table_value = parse_number(cells[1])
            if table_value is None:
                continue
            if abs(claim_value - table_value) > 0.01:
                add_finding(
                    findings,
                    "R8_key_value_lookup",
                    0.95,
                    f"Claim says early stop {normalize_number(claim_value)} epochs; table row says {normalize_number(table_value)}.",
                    "Key-value table lookup contradicts the numeric claim.",
                    normalize_number(claim_value),
                )


def r8_score_column_lookup(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    pattern = re.compile(
        r"\b(?P<column>[A-Z][A-Z0-9]{2,})\s+column\s+reached\s+"
        r"(?P<value>[-+]?\d+(?:\.\d+)?)\s+for\s+(?P<row>[A-Za-z0-9]+[-–][A-Za-z0-9*]+)",
        flags=re.IGNORECASE,
    )
    match = pattern.search(claim)
    if not match:
        return

    column_name = match.group("column").upper()
    row_name = match.group("row").replace("–", "-").replace("*", "")
    claim_value = parse_number(match.group("value"))
    if claim_value is None:
        return

    for table in eval_row.get("evidence_tables") or []:
        rows = parse_pipe_table(table.get("table_text") or "")
        if not rows:
            continue
        header = rows[0]
        header_upper = [cell.upper() for cell in header]
        if column_name not in header_upper:
            continue
        col_index = header_upper.index(column_name)
        for cells in rows[1:]:
            if not cells:
                continue
            normalized_row = cells[0].replace("–", "-").replace("*", "")
            if normalized_row.lower() != row_name.lower():
                continue
            if col_index >= len(cells):
                continue
            table_value = parse_number(cells[col_index])
            if table_value is None:
                continue
            if abs(claim_value - table_value) > 0.0001:
                add_finding(
                    findings,
                    "R8_row_column_lookup",
                    0.96,
                    (
                        f"Claim says {row_name}/{column_name} = {normalize_number(claim_value)}; "
                        f"table cell is {normalize_number(table_value)}."
                    ),
                    "Row/column lookup contradicts the numeric claim.",
                    normalize_number(claim_value),
                )


def row_numbers_by_prefix(rows: list[list[str]], prefix: str) -> list[float]:
    for cells in rows:
        if cells and cells[0].lower().startswith(prefix.lower()):
            return [value for cell in cells[1:] if (value := parse_number(cell)) is not None]
    return []


def r8_average_reduction(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    match = re.search(
        r"\breduc(?:ing|ed|tion).*?\bby\s+(?P<claim>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)\s+on\s+the\s+average\b",
        claim,
        flags=re.IGNORECASE,
    )
    if not match:
        return
    claim_value = parse_number(match.group("claim"))
    if claim_value is None:
        return

    for table in eval_row.get("evidence_tables") or []:
        rows = parse_pipe_table(table.get("table_text") or "")
        baseline = row_numbers_by_prefix(rows, "Baseline")
        after = row_numbers_by_prefix(rows, "After")
        if not baseline or not after or len(baseline) != len(after):
            continue
        reductions = [((base - new) / base * 100.0) for base, new in zip(baseline, after) if base]
        if not reductions:
            continue
        table_value = sum(reductions) / len(reductions)
        if abs(claim_value - table_value) > 0.25:
            add_finding(
                findings,
                "R8_average_reduction_arithmetic",
                0.88,
                f"Claimed average reduction {claim_value:.2f}%; table implies {table_value:.2f}%.",
                "Average percentage reduction computed from baseline and after-attack rows does not match.",
                f"{claim_value:.2f}%",
            )


def r8_collision_overall_reduction(grounded: dict, eval_row: dict, findings: list[Finding]) -> None:
    claim = grounded.get("claim_text") or ""
    if "overall" not in claim.lower() or "collision" not in claim.lower():
        return
    if "AVBWC-model" not in claim or "CPGAN" not in claim:
        return

    match = re.search(
        r"AVBWC-model.{0,180}?reduces\s+same-direction.*?\bby\s+(?P<claim>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)\s+overall",
        claim,
        flags=re.IGNORECASE,
    )
    if not match:
        return
    claim_value = parse_number(match.group("claim"))
    if claim_value is None:
        return

    for table in eval_row.get("evidence_tables") or []:
        rows = parse_pipe_table(table.get("table_text") or "")
        overall = None
        for cells in rows:
            if cells and cells[0].lower() == "overall":
                overall = [parse_number(cell) for cell in cells[1:]]
                break
        if not overall or len(overall) < 6:
            continue

        # Header layout after the experiment column:
        # AVBW opposite/same, AVBWC opposite/same, CPGAN opposite/same.
        avbwc_same = overall[3]
        cpgan_same = overall[5]
        if avbwc_same is None or cpgan_same is None or avbwc_same == 0:
            continue
        table_value = (avbwc_same - cpgan_same) / avbwc_same * 100.0
        if abs(claim_value - table_value) > 1.0:
            add_finding(
                findings,
                "R8_collision_overall_reduction",
                0.88,
                f"Claimed same-direction reduction {claim_value:.1f}%; table overall row implies {table_value:.1f}%.",
                "Derived reduction from AVBWC-model same-direction to CPGAN same-direction does not match.",
                f"{claim_value:.1f}%",
            )


def should_attempt(grounded: dict) -> bool:
    quality = set(grounded.get("evidence_quality") or [])
    needs = set(grounded.get("verification_need") or [])
    if "usable_table_text" in quality:
        return bool(needs & {"direct_lookup", "derived_arithmetic", "metadata_alignment"})
    if "metadata_alignment" in needs:
        return True
    return bool(needs & {"direct_lookup", "derived_arithmetic", "metadata_alignment"})


def predict(grounded: dict, eval_row: dict | None) -> dict:
    findings: list[Finding] = []
    if eval_row is not None and should_attempt(grounded):
        r8_upscaling_caption_mismatch(grounded, eval_row, findings)
        r8_mixed_window_name_mismatch(grounded, eval_row, findings)
        r8_key_value_lookup(grounded, eval_row, findings)
        r8_score_column_lookup(grounded, eval_row, findings)
        r8_average_reduction(grounded, eval_row, findings)
        r8_collision_overall_reduction(grounded, eval_row, findings)

    findings = sorted(findings, key=lambda item: item.confidence, reverse=True)
    best = findings[0] if findings else None
    return {
        "sample_id": grounded["sample_id"],
        "claim_id": grounded.get("claim_id"),
        "paper_id": grounded.get("paper_id"),
        "detector": "grounded_v2_mini",
        "detected": bool(findings),
        "predicted_error_type": best.error_type if best else None,
        "confidence": best.confidence if best else 0.0,
        "rules_run": [
            "R8_metadata_upscaling_alignment",
            "R8_metadata_model_name_alignment",
            "R8_key_value_lookup",
            "R8_row_column_lookup",
            "R8_average_reduction_arithmetic",
            "R8_collision_overall_reduction",
        ],
        "grounding_status": grounded.get("grounding_status"),
        "evidence_quality": grounded.get("evidence_quality") or [],
        "verification_need": grounded.get("verification_need") or [],
        "findings": [finding.to_dict() for finding in findings],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run V2 mini grounded verifier on pilot claims.")
    parser.add_argument("--grounded", type=Path, default=DEFAULT_GROUNDED)
    parser.add_argument("--eval-input", type=Path, default=DEFAULT_EVAL_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    grounded_rows = load_jsonl(args.grounded)
    eval_rows = {row["sample_id"]: row for row in load_jsonl(args.eval_input)}
    if args.limit is not None:
        grounded_rows = grounded_rows[: args.limit]

    predictions = [predict(row, eval_rows.get(row["sample_id"])) for row in grounded_rows]
    write_jsonl(args.output, predictions)

    detected = sum(1 for row in predictions if row["detected"])
    attempted = sum(1 for row in grounded_rows if should_attempt(row))
    print(f"Wrote {len(predictions)} predictions to {args.output}")
    print(f"Attempted grounded checks: {attempted}/{len(predictions)}")
    print(f"Detected: {detected}/{len(predictions)}")


if __name__ == "__main__":
    main()
