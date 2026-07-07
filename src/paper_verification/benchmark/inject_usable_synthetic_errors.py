#!/usr/bin/env python3
"""
Inject phase-1 synthetic numerical errors into quality-filtered claims.

This script uses only claims that passed the quality gate. It applies three
conservative injection rules:

1. p_value_significance_flip
2. improvement_value_mismatch
3. metric_value_perturbation

Input:
  data/paper_collection/claims/usable_claims.jsonl

Output:
  data/paper_collection/synthetic_errors/corrupted_claims.jsonl
  data/paper_collection/synthetic_errors/labels.jsonl
  data/paper_collection/synthetic_errors/injection_summary.json
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


DEFAULT_INPUT = Path("data/paper_collection/claims/usable_claims.jsonl")
DEFAULT_OUTPUT_DIR = Path("data/paper_collection/synthetic_errors")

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
}
SETUP_SECTION_KEYWORDS = {
    "experimental setup",
    "experiment setup",
    "experiment settings",
    "experimental settings",
    "implementation",
    "implementation details",
    "training details",
    "training setup",
    "training configuration",
    "hyperparameter",
    "hyperparameters",
    "dataset and experiment details",
    "compute resources",
}
HYPERPARAMETER_TERMS = {
    "learning rate",
    "weight decay",
    "epoch",
    "epochs",
    "batch size",
    "optimizer",
    "dropout",
    "warmup",
    "patience",
    "random seed",
    "seed",
    "beta1",
    "beta2",
    "gpu",
    "gpus",
    "training",
}
IMPROVEMENT_KEYWORDS = {
    "improve",
    "improves",
    "improved",
    "improvement",
    "increase",
    "increases",
    "increased",
    "gain",
    "gains",
    "outperform",
    "outperforms",
    "higher",
    "lower",
    "better",
}
P_VALUE_RE = re.compile(r"\bp\s*(?:=|<|>|<=|>=)?\s*(?P<value>0?\.\d+)", re.IGNORECASE)
MODEL_VERSION_RE = re.compile(
    r"\b(?:gpt|llama|qwen|phi|mistral|bert|roberta|t5|bart|vit|yolo|clip|dino|"
    r"resnet|codellama|deepseek)[A-Za-z0-9_.-]*(?:[- ]?\d+(?:\.\d+)?){1,3}\s*[bBmM]?\b"
)


@dataclass
class NumberOccurrence:
    value: str
    text_value: str
    start: int
    end: int
    score: int


@dataclass
class Injection:
    rule_id: str
    error_type: str
    original_value: str
    modified_value: str
    modified_text: str
    target_number_index: int
    explanation: str


def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def parse_decimal(value: str) -> Decimal | None:
    cleaned = value.strip().lower()
    cleaned = cleaned.replace("\\%", "").replace("%", "").replace("percent", "")
    cleaned = cleaned.replace(",", ".")
    cleaned = re.sub(r"[^0-9+\-.]", "", cleaned)
    if not cleaned or cleaned in {"+", "-", ".", "+.", "-."}:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def decimal_places(value: str) -> int:
    match = re.search(r"[\.,](\d+)", value)
    return len(match.group(1)) if match else 0


def format_like(original_text_value: str, value: Decimal) -> str:
    has_escaped_percent = "\\%" in original_text_value
    has_percent = "%" in original_text_value
    uses_comma = "," in original_text_value and "." not in original_text_value
    places = decimal_places(original_text_value)
    quant = Decimal("1") if places == 0 else Decimal("1").scaleb(-places)
    rounded = value.quantize(quant, rounding=ROUND_HALF_UP)
    text = f"{rounded:f}"
    if places == 0:
        text = text.split(".")[0]
    if uses_comma:
        text = text.replace(".", ",")
    if has_escaped_percent:
        text += "\\%"
    elif has_percent:
        text += "%"
    return text


def contains_keyword(text: str, keyword: str) -> bool:
    if re.fullmatch(r"[a-z0-9]+", keyword):
        return re.search(rf"\b{re.escape(keyword)}\b", text, flags=re.IGNORECASE) is not None
    return keyword.lower() in text.lower()


def contains_any(text: str, keywords: set[str]) -> bool:
    return any(contains_keyword(text, keyword) for keyword in keywords)


def is_setup_section(claim: dict) -> bool:
    section_title = str(claim.get("section_title") or "")
    return contains_any(section_title, SETUP_SECTION_KEYWORDS)


def occurrence_pattern(value: str) -> re.Pattern:
    escaped = re.escape(value)
    return re.compile(rf"(?<![A-Za-z0-9_.-]){escaped}(?:\s*\\?%)?(?![A-Za-z0-9_.-])")


def find_occurrences(claim: dict) -> list[NumberOccurrence]:
    text = claim["claim_text"]
    occurrences: list[NumberOccurrence] = []
    seen_spans: set[tuple[int, int]] = set()

    for value in claim.get("values", []):
        parsed = parse_decimal(value)
        if parsed is None:
            continue
        for match in occurrence_pattern(value).finditer(text):
            span = (match.start(), match.end())
            if span in seen_spans:
                continue
            seen_spans.add(span)
            text_value = match.group(0)
            window = text[max(0, match.start() - 70) : min(len(text), match.end() + 70)].lower()
            model_window = text[max(0, match.start() - 25) : min(len(text), match.end() + 25)]
            score = 0
            if "." in value or "," in value:
                score += 3
            if "%" in text_value or "\\%" in text_value:
                score += 4
            if Decimal("0") <= parsed <= Decimal("1"):
                score += 2
            if Decimal("30") <= parsed <= Decimal("100"):
                score += 1
            if contains_any(window, METRIC_KEYWORDS):
                score += 4
            if contains_any(window, IMPROVEMENT_KEYWORDS):
                score += 3
            if parsed == parsed.to_integral_value() and Decimal("0") <= parsed <= Decimal("30"):
                score -= 3
            if Decimal("1900") <= parsed <= Decimal("2100"):
                score -= 8
            if MODEL_VERSION_RE.search(model_window):
                score -= 8
            occurrences.append(
                NumberOccurrence(
                    value=value,
                    text_value=text_value,
                    start=match.start(),
                    end=match.end(),
                    score=score,
                )
            )

    return sorted(occurrences, key=lambda item: (item.score, -item.start), reverse=True)


def replace_span(text: str, start: int, end: int, replacement: str) -> str:
    return text[:start] + replacement + text[end:]


def perturb_value(original_text_value: str, rule_id: str) -> str | None:
    parsed = parse_decimal(original_text_value)
    if parsed is None:
        return None

    if rule_id == "p_value_significance_flip":
        modified = Decimal("0.080") if parsed < Decimal("0.05") else Decimal("0.010")
    elif "%" in original_text_value or "\\%" in original_text_value:
        modified = parsed + Decimal("5")
    elif Decimal("0") <= parsed <= Decimal("1"):
        modified = parsed + Decimal("0.05")
        if modified > Decimal("1"):
            modified = parsed - Decimal("0.05")
    elif Decimal("1") < parsed <= Decimal("100"):
        modified = parsed + Decimal("5")
    else:
        modified = parsed * Decimal("1.15")

    modified_text_value = format_like(original_text_value, modified)
    if modified_text_value == original_text_value:
        modified_text_value = format_like(original_text_value, modified + Decimal("1"))
    return modified_text_value


def inject_p_value(claim: dict) -> Injection | None:
    text = claim["claim_text"]
    match = P_VALUE_RE.search(text)
    if match is None:
        return None
    original_text_value = match.group("value")
    modified_value = perturb_value(original_text_value, "p_value_significance_flip")
    if modified_value is None:
        return None
    modified_text = replace_span(text, match.start("value"), match.end("value"), modified_value)
    if modified_text == text:
        return None
    return Injection(
        rule_id="p_value_significance_flip",
        error_type="statistical_significance_mismatch",
        original_value=original_text_value,
        modified_value=modified_value,
        modified_text=modified_text,
        target_number_index=0,
        explanation=f"Changed the reported p-value from {original_text_value} to {modified_value}.",
    )


def inject_from_occurrence(claim: dict, rule_id: str, error_type: str) -> Injection | None:
    occurrences = find_occurrences(claim)
    if rule_id in {"improvement_value_mismatch", "metric_value_perturbation"} and is_setup_section(claim):
        return None
    if rule_id == "improvement_value_mismatch":
        filtered = []
        text = claim["claim_text"]
        for occurrence in occurrences:
            parsed = parse_decimal(occurrence.text_value)
            if parsed is None:
                continue
            local_window = text[
                max(0, occurrence.start - 80) : min(len(text), occurrence.end + 80)
            ]
            if contains_any(local_window, HYPERPARAMETER_TERMS):
                continue
            if contains_any(local_window, IMPROVEMENT_KEYWORDS) or contains_any(
                local_window, METRIC_KEYWORDS
            ):
                if not (parsed == parsed.to_integral_value() and parsed > Decimal("100")):
                    filtered.append(occurrence)
        occurrences = filtered
    if rule_id == "metric_value_perturbation":
        filtered = []
        text = claim["claim_text"]
        for occurrence in occurrences:
            parsed = parse_decimal(occurrence.text_value)
            if parsed is None:
                continue
            local_window = text[
                max(0, occurrence.start - 80) : min(len(text), occurrence.end + 80)
            ]
            has_local_metric = contains_any(local_window, METRIC_KEYWORDS)
            has_hyperparameter_context = contains_any(local_window, HYPERPARAMETER_TERMS)
            has_percent = "%" in occurrence.text_value or "\\%" in occurrence.text_value
            is_metric_like_decimal = Decimal("0") <= parsed <= Decimal("1") and has_local_metric
            if has_hyperparameter_context:
                continue
            if has_percent or is_metric_like_decimal or has_local_metric:
                if not (parsed == parsed.to_integral_value() and parsed > Decimal("100")):
                    filtered.append(occurrence)
        occurrences = filtered
    if not occurrences:
        return None
    target = occurrences[0]
    if target.score < 0:
        return None
    modified_value = perturb_value(target.text_value, rule_id)
    if modified_value is None:
        return None
    modified_text = replace_span(claim["claim_text"], target.start, target.end, modified_value)
    if modified_text == claim["claim_text"]:
        return None
    return Injection(
        rule_id=rule_id,
        error_type=error_type,
        original_value=target.text_value,
        modified_value=modified_value,
        modified_text=modified_text,
        target_number_index=target.start,
        explanation=f"Changed a reported numerical value from {target.text_value} to {modified_value}.",
    )


def choose_injection(claim: dict) -> Injection | None:
    text = claim["claim_text"]
    lowered = text.lower()

    has_statistical_p_value = (
        "p-value" in lowered
        or "p value" in lowered
        or ("significant" in lowered and P_VALUE_RE.search(text))
    )
    if has_statistical_p_value:
        injected = inject_p_value(claim)
        if injected is not None:
            return injected

    if contains_any(lowered, IMPROVEMENT_KEYWORDS):
        injected = inject_from_occurrence(
            claim,
            rule_id="improvement_value_mismatch",
            error_type="improvement_arithmetic_mismatch",
        )
        if injected is not None:
            return injected

    if contains_any(lowered, METRIC_KEYWORDS):
        return inject_from_occurrence(
            claim,
            rule_id="metric_value_perturbation",
            error_type="metric_value_mismatch",
        )

    return None


def build_rows(claims: list[dict], limit_per_paper: int) -> tuple[list[dict], list[dict], Counter]:
    counts_by_paper: Counter[str] = Counter()
    rule_counts: Counter[str] = Counter()
    corrupted_rows: list[dict] = []
    label_rows: list[dict] = []

    for claim in claims:
        paper_id = claim["paper_id"]
        if counts_by_paper[paper_id] >= limit_per_paper:
            continue
        injection = choose_injection(claim)
        if injection is None:
            continue

        error_id = f"{claim['claim_id']}_{injection.rule_id}_err"
        corrupted_row = {
            "error_id": error_id,
            "claim_id": claim["claim_id"],
            "paper_id": paper_id,
            "section_id": claim.get("section_id"),
            "section_title": claim.get("section_title"),
            "original_text": claim["claim_text"],
            "modified_text": injection.modified_text,
            "source": claim.get("source"),
            "injection_rule": injection.rule_id,
        }
        if claim.get("evidence_table_ids"):
            corrupted_row["evidence_table_ids"] = claim["evidence_table_ids"]
            corrupted_row["evidence_tables"] = claim.get("evidence_tables", [])

        label_row = {
            "error_id": error_id,
            "claim_id": claim["claim_id"],
            "paper_id": paper_id,
            "section_id": claim.get("section_id"),
            "section_title": claim.get("section_title"),
            "error_type": injection.error_type,
            "original_value": injection.original_value,
            "modified_value": injection.modified_value,
            "label": "inconsistent",
            "injection_rule": injection.rule_id,
            "target_number_index": injection.target_number_index,
            "explanation": injection.explanation,
        }
        if claim.get("evidence_table_ids"):
            label_row["evidence_table_ids"] = claim["evidence_table_ids"]

        corrupted_rows.append(corrupted_row)
        label_rows.append(label_row)
        counts_by_paper[paper_id] += 1
        rule_counts[injection.rule_id] += 1

    return corrupted_rows, label_rows, rule_counts


def write_summary(path: Path, claims: list[dict], corrupted_rows: list[dict], rule_counts: Counter) -> None:
    summary = {
        "input_claims": len(claims),
        "corrupted_claims": len(corrupted_rows),
        "papers_with_errors": len({row["paper_id"] for row in corrupted_rows}),
        "rule_counts": dict(rule_counts),
        "input_file": str(DEFAULT_INPUT),
        "note": "Phase-1 synthetic injection from usable claims only.",
    }
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inject phase-1 synthetic errors into usable claims.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--limit-per-paper", type=int, default=5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    claims = load_jsonl(args.input)
    corrupted_rows, label_rows, rule_counts = build_rows(claims, args.limit_per_paper)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    corrupted_path = args.output_dir / "corrupted_claims.jsonl"
    labels_path = args.output_dir / "labels.jsonl"
    summary_path = args.output_dir / "injection_summary.json"

    write_jsonl(corrupted_path, corrupted_rows)
    write_jsonl(labels_path, label_rows)
    write_summary(summary_path, claims, corrupted_rows, rule_counts)

    print(f"Input claims: {len(claims)}")
    print(f"Wrote {len(corrupted_rows)} corrupted claims to {corrupted_path}")
    print(f"Wrote {len(label_rows)} labels to {labels_path}")
    print(f"Rule counts: {dict(rule_counts)}")
    print(f"Wrote summary to {summary_path}")


if __name__ == "__main__":
    main()
