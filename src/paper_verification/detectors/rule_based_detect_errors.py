#!/usr/bin/env python3
"""Rule-based detector for the pilot evaluation set.

This is a real detector: it reads only the current claim/evidence fields from
`pilot_eval_set.jsonl`, not `original_text`, `original_value`, or gold labels.

Implemented MVP rules:

- R1: numeric range / metric bound
- R3: improvement arithmetic
- R6: significance / p-value consistency

R8 text-table matching is left for the next iteration because it requires more
careful entity/metric/table alignment.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path


DEFAULT_INPUT = Path("data/paper_collection/evaluation/pilot_eval_set.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/predictions/rule_pilot_predictions.jsonl")

NUMBER_RE = re.compile(
    r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:[.,]\d+)?\s*(?:\\?%|percent|pp|percentage points?)?",
    re.IGNORECASE,
)
P_VALUE_RE = re.compile(
    r"\bp\s*(?:=|<|<=|>|>=)?\s*(?:0?\.\d+|\d+(?:\.\d+)?)",
    re.IGNORECASE,
)

BOUNDED_METRIC_RE = re.compile(
    r"\b(accuracy|precision|recall|f1(?:-score)?|auc|auroc|mAP|macro-f1|micro-f1)\b",
    re.IGNORECASE,
)

SIGNIFICANT_RE = re.compile(
    r"\b(significant|significantly|statistically significant)\b",
    re.IGNORECASE,
)
NOT_SIGNIFICANT_RE = re.compile(
    r"\b("
    r"not significant|not statistically significant|no significant difference|"
    r"no statistically significant|did not reveal statistically significant|"
    r"did not show statistically significant|insignificant"
    r")\b",
    re.IGNORECASE,
)


@dataclass
class NumberToken:
    raw: str
    value: float
    start: int
    end: int
    has_percent: bool


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def parse_number(raw: str) -> float | None:
    cleaned = raw.lower()
    cleaned = cleaned.replace("percent", "")
    cleaned = cleaned.replace("percentage point", "")
    cleaned = cleaned.replace("percentage points", "")
    cleaned = cleaned.replace("pp", "")
    cleaned = cleaned.replace("%", "")
    # Treat "1,1" as decimal comma, but "1,000" as a thousands separator.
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


def extract_numbers(text: str) -> list[NumberToken]:
    tokens = []
    for match in NUMBER_RE.finditer(text):
        raw = match.group(0).strip()
        value = parse_number(raw)
        if value is None:
            continue
        tokens.append(
            NumberToken(
                raw=raw,
                value=value,
                start=match.start(),
                end=match.end(),
                has_percent=("%" in raw or "\\%" in raw or "percent" in raw.lower()),
            )
        )
    return tokens


def window(text: str, start: int, end: int, size: int = 70) -> str:
    return text[max(0, start - size) : min(len(text), end + size)]


def add_finding(
    findings: list[dict],
    rule_id: str,
    error_type: str,
    confidence: float,
    evidence: str,
    value: str | None = None,
) -> None:
    findings.append(
        {
            "rule_id": rule_id,
            "error_type": error_type,
            "confidence": confidence,
            "evidence": evidence,
            "value": value,
        }
    )


def r1_numeric_range_bound(row: dict, findings: list[dict]) -> None:
    text = row.get("claim_text", "")

    for token in extract_numbers(text):
        context = window(text, token.start, token.end).lower()

        if token.has_percent and (token.value < 0 or token.value > 100):
            add_finding(
                findings,
                "R1_numeric_range_bound",
                "domain_bound_violation",
                0.96,
                f"Percentage value {token.raw} is outside the valid [0, 100] range.",
                token.raw,
            )
            continue

        # Decimal-valued bounded ML metrics: accuracy=1.25, F1=1.1, AUC<1.1.
        # Keep this conservative: only flag numbers close to a metric mention and
        # just above the [0, 1] range. This avoids false positives from years,
        # feature counts, negative drops, and percentages reported on a 0-100 scale.
        local_metric = bool(BOUNDED_METRIC_RE.search(context))
        if (
            local_metric
            and not token.has_percent
            and "." in token.raw.replace(",", ".")
            and 1.0001 < token.value <= 2.0
        ):
            add_finding(
                findings,
                "R1_numeric_range_bound",
                "domain_bound_violation",
                0.88,
                f"Decimal bounded metric value {token.raw} is above 1.0.",
                token.raw,
            )


def find_p_values(text: str) -> list[NumberToken]:
    tokens = []
    for match in P_VALUE_RE.finditer(text):
        raw_expr = match.group(0)
        value_match = re.search(r"(?:0?\.\d+|\d+(?:\.\d+)?)", raw_expr)
        if not value_match:
            continue
        value_raw = value_match.group(0)
        value = parse_number(value_raw)
        if value is None:
            continue
        tokens.append(
            NumberToken(
                raw=raw_expr.strip(),
                value=value,
                start=match.start(),
                end=match.end(),
                has_percent=False,
            )
        )
    return tokens


def r6_significance_pvalue(row: dict, findings: list[dict]) -> None:
    text = row.get("claim_text", "")
    lowered = text.lower()
    p_values = find_p_values(text)
    if not p_values:
        return

    says_not_significant = bool(NOT_SIGNIFICANT_RE.search(lowered))
    says_significant = bool(SIGNIFICANT_RE.search(lowered)) and not says_not_significant

    for token in p_values:
        if says_significant and token.value >= 0.05:
            add_finding(
                findings,
                "R6_significance_pvalue",
                "statistical_significance_mismatch",
                0.94,
                f"Claim states significance, but {token.raw} is not below 0.05.",
                token.raw,
            )
        elif says_not_significant and token.value < 0.05:
            add_finding(
                findings,
                "R6_significance_pvalue",
                "statistical_significance_mismatch",
                0.90,
                f"Claim states non-significance, but {token.raw} is below 0.05.",
                token.raw,
            )


def r3_improvement_arithmetic(row: dict, findings: list[dict]) -> None:
    text = row.get("claim_text", "")
    lowered = text.lower()
    if not re.search(r"\b(from|increase|increased|improve|improved|gain|delta|drop|decrease)\b", lowered):
        return

    # Conservative pattern for "from A to B by X".
    patterns = [
        re.compile(
            r"from\s+(?P<a>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)?\s+to\s+"
            r"(?P<b>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)?"
            r".{0,100}?\b(?:by|gain(?:ed)?(?: of)?|improvement(?: of)?|increase(?: of)?)\s+"
            r"(?P<x>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent|pp|points?)?",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?:increase|improvement|gain)\s+(?:by|of)\s+"
            r"(?P<x>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent|pp|points?)?"
            r".{0,100}?from\s+(?P<a>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)?\s+to\s+"
            r"(?P<b>[-+]?\d+(?:\.\d+)?)\s*(?:\\?%|percent)?",
            re.IGNORECASE,
        ),
    ]
    for pattern in patterns:
        for match in pattern.finditer(text):
            start = parse_number(match.group("a"))
            end = parse_number(match.group("b"))
            stated = parse_number(match.group("x"))
            if start is None or end is None or stated is None:
                continue
            abs_delta = end - start
            rel_delta = ((end - start) / start * 100) if start else None
            tolerance = 0.15
            abs_ok = abs(stated - abs_delta) <= tolerance
            rel_ok = rel_delta is not None and abs(stated - rel_delta) <= tolerance
            if not abs_ok and not rel_ok:
                add_finding(
                    findings,
                    "R3_improvement_arithmetic",
                    "arithmetic_triple_mismatch",
                    0.88,
                    (
                        f"Reported change {stated:g} does not match "
                        f"absolute delta {abs_delta:g}"
                        + (f" or relative delta {rel_delta:g}%." if rel_delta is not None else ".")
                    ),
                    match.group("x"),
                )


def predict(row: dict) -> dict:
    findings: list[dict] = []
    r1_numeric_range_bound(row, findings)
    r6_significance_pvalue(row, findings)
    r3_improvement_arithmetic(row, findings)

    findings = sorted(findings, key=lambda item: item["confidence"], reverse=True)
    best = findings[0] if findings else None

    return {
        "sample_id": row["sample_id"],
        "claim_id": row["claim_id"],
        "paper_id": row["paper_id"],
        "detected": bool(findings),
        "predicted_error_type": best["error_type"] if best else None,
        "confidence": best["confidence"] if best else 0.0,
        "detector": "rule_based_pilot_v1",
        "rules_run": [
            "R1_numeric_range_bound",
            "R6_significance_pvalue",
            "R3_improvement_arithmetic",
        ],
        "findings": findings,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run rule-based pilot detector.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = load_jsonl(args.input)
    predictions = [predict(row) for row in rows]
    write_jsonl(args.output, predictions)
    detected = sum(1 for row in predictions if row["detected"])
    print(f"Wrote {len(predictions)} predictions to {args.output}")
    print(f"Detected: {detected}/{len(predictions)}")


if __name__ == "__main__":
    main()
