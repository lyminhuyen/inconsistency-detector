#!/usr/bin/env python3
"""Ground pilot claims to local quantitative evidence.

This is the Ground-layer MVP for Retrieve-Ground-Verify. It is deliberately
heuristic: it extracts claim number spans, links referenced tables already
available in the pilot input, and records value-level table matches when the
same normalized number appears in the table text. It does not read gold labels
and does not decide consistency.

Run from repository root:

    python3 src/paper_verification/grounding/ground_claims.py

Outputs:
    data/paper_collection/grounding/grounded_pilot.jsonl
    data/paper_collection/grounding/grounding_audit.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable
from pathlib import Path

try:
    from .schema import (
        EvidenceCell,
        EvidenceQuality,
        EvidenceSpan,
        GroundedClaim,
        GroundingAuditRow,
        TextSpan,
        VerificationNeed,
    )
except ImportError:  # Allows direct script execution.
    from schema import (
        EvidenceCell,
        EvidenceQuality,
        EvidenceSpan,
        GroundedClaim,
        GroundingAuditRow,
        TextSpan,
        VerificationNeed,
    )


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "data" / "paper_collection" / "evaluation" / "pilot_eval_set.jsonl"
DEFAULT_GROUNDED_OUTPUT = ROOT / "data" / "paper_collection" / "grounding" / "grounded_pilot.jsonl"
DEFAULT_AUDIT_OUTPUT = ROOT / "data" / "paper_collection" / "grounding" / "grounding_audit.jsonl"

NUMBER_RE = re.compile(
    r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:[.,]\d+)?(?:\s*(?:\\?%|percent|pp|percentage points?))?",
    re.IGNORECASE,
)
UNIT_AFTER_RE = re.compile(r"\s*(cm|mm|m|s/iter|seconds?|ms|hours?|days?|runs?|folds?|samples?|tweets?)\b", re.I)
DATASET_RE = re.compile(
    r"\b[A-Z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*(?:04|08|10|14|15|16|17|18|19|20|21|22|23)?\b"
)
METRIC_RE = re.compile(
    r"\b("
    r"accuracy|precision|recall|f1(?:-score)?|auc|auroc|map|micro|macro|"
    r"p-value|p value|training time|training speed|loss|score|rate|"
    r"significance|perplexity|bleu|rouge"
    r")\b",
    re.IGNORECASE,
)
MODEL_HINT_RE = re.compile(
    r"\b[A-Z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)+(?:\b|(?=[,.;:]))|\b[A-Z]{2,}[A-Za-z0-9]*\b"
)
COMPARISON_RE = re.compile(
    r"\b("
    r"higher|lower|increase|increased|improve|improved|improvement|"
    r"decrease|decreased|drop|dropped|outperform|outperforms|better|worse|"
    r"narrowed|compared|from|to|than|significant|not significant"
    r")\b",
    re.IGNORECASE,
)
TABLE_VALUE_WITH_SUFFIX_RE = re.compile(
    r"^\s*(?P<value>[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:[.,]\d+)?(?:\s*(?:\\?%|percent|pp|percentage points?))?)"
    r"\s*[_±]\s*[-+]?\d+(?:[.,]\d+)?",
    re.IGNORECASE,
)
DERIVED_ARITHMETIC_RE = re.compile(
    r"\b("
    r"average|mean|overall|gain|improvement|increase|decrease|drop|reduction|"
    r"reduced|lower|higher|compared|from|to|by|difference|delta|boost"
    r")\b",
    re.IGNORECASE,
)
METADATA_ALIGNMENT_RE = re.compile(r"\b(upscaling|epoch|epochs|mixed-\d+|fold|folds|window|setting|task)\b", re.I)


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def parse_number(raw: str) -> float | None:
    suffix_match = TABLE_VALUE_WITH_SUFFIX_RE.match(raw)
    if suffix_match:
        raw = suffix_match.group("value")

    if re.search(r"[A-Za-z]", raw):
        allowed_words = ("percent", "percentage point", "percentage points", "pp")
        without_allowed = raw.lower()
        for word in allowed_words:
            without_allowed = without_allowed.replace(word, "")
        if re.search(r"[A-Za-z]", without_allowed):
            return None

    cleaned = raw.lower()
    cleaned = cleaned.replace("\\%", "")
    cleaned = cleaned.replace("%", "")
    cleaned = cleaned.replace("percent", "")
    cleaned = cleaned.replace("percentage point", "")
    cleaned = cleaned.replace("percentage points", "")
    cleaned = cleaned.replace("pp", "")
    cleaned = cleaned.strip()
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


def canonical_number(raw: str) -> str | None:
    value = parse_number(raw)
    if value is None:
        return None
    if value.is_integer():
        return str(int(value))
    return f"{value:.8f}".rstrip("0").rstrip(".")


def context_window(text: str, start: int, end: int, size: int = 80) -> str:
    return text[max(0, start - size) : min(len(text), end + size)]


def detect_unit(text: str, start: int, end: int, raw: str) -> str | None:
    lowered = raw.lower()
    if "\\%" in lowered or "%" in lowered or "percent" in lowered:
        return "%"
    if "pp" in lowered or "percentage point" in lowered:
        return "percentage_points"
    match = UNIT_AFTER_RE.match(text[end : end + 24])
    if match:
        return match.group(1)
    return None


def is_inside_reference(text: str, start: int) -> bool:
    ref_start = text.rfind("[ref:", 0, start)
    if ref_start == -1:
        return False
    ref_end = text.find("]", ref_start)
    return ref_end != -1 and start < ref_end


def is_embedded_numeric_token(text: str, start: int, end: int) -> bool:
    prev_char = text[start - 1] if start > 0 else ""
    next_char = text[end] if end < len(text) else ""
    unit_after = bool(UNIT_AFTER_RE.match(text[end : end + 24]))
    if prev_char.isalpha() or prev_char in {"_", ":"}:
        return True
    if next_char.isalpha() and not unit_after:
        return True
    if next_char == "_":
        # Table parsers sometimes encode "value _ uncertainty" as one cell,
        # e.g. "75.4_ 5.9". Keep the leading value match in that case.
        if re.match(r"_\s*[-+]?\d", text[end : end + 12]):
            return False
        return True
    if next_char == ":":
        return True
    return False


def extract_claim_spans(text: str) -> list[TextSpan]:
    spans = []
    for match in NUMBER_RE.finditer(text):
        if is_inside_reference(text, match.start()) or is_embedded_numeric_token(text, match.start(), match.end()):
            continue
        raw = match.group(0).strip()
        value = parse_number(raw)
        if value is None:
            continue
        spans.append(
            TextSpan(
                text=raw,
                start=match.start(),
                end=match.end(),
                kind="number",
                value=value,
                unit=detect_unit(text, match.start(), match.end(), raw),
                context=context_window(text, match.start(), match.end()),
            )
        )
    return spans


def first_match(pattern: re.Pattern, text: str) -> str | None:
    match = pattern.search(text)
    if not match:
        return None
    return match.group(0)


def extract_metric(text: str) -> str | None:
    match = METRIC_RE.search(text)
    if not match:
        return None
    return match.group(0).lower()


def extract_dataset(text: str) -> str | None:
    stopwords = {
        "Table",
        "Figure",
        "Tab",
        "Fig",
        "Results",
        "Additionally",
        "However",
        "Therefore",
        "When",
        "With",
        "Compared",
    }
    candidates = [m.group(0) for m in DATASET_RE.finditer(text)]
    for candidate in candidates:
        if candidate not in stopwords and any(ch.isdigit() or ch.isupper() for ch in candidate[1:]):
            return candidate
    return None


def extract_relation(text: str) -> tuple[str | None, str | None]:
    relation_terms = [m.group(0).lower() for m in COMPARISON_RE.finditer(text)]
    if not relation_terms:
        return None, None
    comparison = ", ".join(dict.fromkeys(relation_terms[:5]))
    if any(term in relation_terms for term in ["higher", "increase", "increased", "improve", "improved", "better"]):
        return "increase_or_better", comparison
    if any(term in relation_terms for term in ["lower", "decrease", "decreased", "drop", "dropped", "worse"]):
        return "decrease_or_worse", comparison
    if "not significant" in relation_terms:
        return "not_significant", comparison
    if "significant" in relation_terms:
        return "significant", comparison
    return "comparison", comparison


def evidence_numbers_by_canonical(table_text: str) -> dict[str, list[re.Match]]:
    matches: dict[str, list[re.Match]] = {}
    for match in NUMBER_RE.finditer(table_text):
        if is_embedded_numeric_token(table_text, match.start(), match.end()):
            continue
        canon = canonical_number(match.group(0))
        if canon is None:
            continue
        matches.setdefault(canon, []).append(match)
    return matches


def canonical_cell_number(cell_text: str) -> str | None:
    suffix_match = TABLE_VALUE_WITH_SUFFIX_RE.match(cell_text)
    if suffix_match:
        return canonical_number(suffix_match.group("value"))
    return canonical_number(cell_text)


def locate_table_cell(table: dict, value_text: str) -> EvidenceCell | None:
    table_text = table.get("table_text") or ""
    target = canonical_number(value_text)
    if target is None:
        return None

    lines = table_text.splitlines()
    header_hint: str | None = None
    for row_index, line in enumerate(lines):
        parts = [part.strip() for part in line.split("|")]
        for column_index, part in enumerate(parts):
            if canonical_cell_number(part) == target:
                if row_index > 0:
                    headers = [item.strip() for item in lines[row_index - 1].split("|")]
                    if column_index < len(headers):
                        header_hint = headers[column_index]
                return EvidenceCell(
                    table_id=table.get("table_id") or "",
                    table_label=table.get("label"),
                    row_index=row_index,
                    column_index=column_index,
                    value=part,
                    row_text=line,
                    column_hint=header_hint,
                )
    return None


def match_evidence(row: dict, claim_values: list[TextSpan]) -> tuple[list[EvidenceSpan], list[EvidenceCell]]:
    spans: list[EvidenceSpan] = []
    cells: list[EvidenceCell] = []
    seen_spans: set[tuple[str, int, int, str | None]] = set()
    seen_cells: set[tuple[str, int | None, int | None, str]] = set()

    for table in row.get("evidence_tables") or []:
        table_text = table.get("table_text") or ""
        by_number = evidence_numbers_by_canonical(table_text)
        for claim_value in claim_values:
            canon = canonical_number(claim_value.text)
            if canon is None or canon not in by_number:
                continue
            for match in by_number[canon][:2]:
                key = (table.get("table_id") or "", match.start(), match.end(), claim_value.text)
                if key not in seen_spans:
                    seen_spans.add(key)
                    spans.append(
                        EvidenceSpan(
                            evidence_id=table.get("table_id") or "",
                            evidence_kind="table",
                            text=match.group(0).strip(),
                            start=match.start(),
                            end=match.end(),
                            matched_value=claim_value.text,
                            table_label=table.get("label"),
                            context=context_window(table_text, match.start(), match.end()),
                        )
                    )
                cell = locate_table_cell(table, claim_value.text)
                if cell:
                    cell_key = (cell.table_id, cell.row_index, cell.column_index, cell.value)
                    if cell_key not in seen_cells:
                        seen_cells.add(cell_key)
                        cells.append(cell)
    return spans, cells


def table_has_structured_values(table: dict) -> bool:
    text = table.get("table_text") or ""
    if not text:
        return False
    non_caption_lines = [
        line
        for line in text.splitlines()
        if line.strip() and not line.lower().strip().startswith("caption:")
    ]
    return any("|" in line and NUMBER_RE.search(line) for line in non_caption_lines)


def table_has_value_format_issue(row: dict, claim_values: list[TextSpan]) -> bool:
    claim_canons = {canonical_number(value.text) for value in claim_values}
    claim_canons.discard(None)
    if not claim_canons:
        return False

    for table in row.get("evidence_tables") or []:
        table_text = table.get("table_text") or ""
        for cell in re.split(r"[|\n]", table_text):
            if "_" not in cell and "±" not in cell:
                continue
            canon = canonical_cell_number(cell)
            if canon in claim_canons:
                return True
    return False


def evidence_quality_flags(row: dict, claim_values: list[TextSpan]) -> list[EvidenceQuality]:
    evidence_tables = row.get("evidence_tables") or []
    if not evidence_tables and not row.get("evidence_table_ids"):
        return ["no_table_evidence"]

    flags: list[EvidenceQuality] = []
    has_usable = any(table_has_structured_values(table) for table in evidence_tables)
    if has_usable:
        flags.append("usable_table_text")
    else:
        flags.append("caption_only_table")

    if table_has_value_format_issue(row, claim_values):
        flags.append("value_format_issue")

    return flags


def verification_need_flags(
    row: dict,
    claim_values: list[TextSpan],
    evidence_spans: list[EvidenceSpan],
    quality_flags: list[EvidenceQuality],
) -> list[VerificationNeed]:
    text = row.get("claim_text") or ""
    if "no_table_evidence" in quality_flags:
        return ["text_only_check"]
    if "caption_only_table" in quality_flags:
        needs: list[VerificationNeed] = ["table_parse_needed"]
        table_text = "\n".join(table.get("table_text") or "" for table in row.get("evidence_tables") or [])
        if METADATA_ALIGNMENT_RE.search(text) or re.search(r"\b\d+\s+upscaling\b", text + "\n" + table_text, re.I):
            needs.append("metadata_alignment")
        return needs

    values_count = len(claim_values)
    needs: list[VerificationNeed] = []

    if "value_format_issue" in quality_flags:
        needs.append("direct_lookup")
    if DERIVED_ARITHMETIC_RE.search(text) and (values_count >= 2 or not evidence_spans):
        needs.append("derived_arithmetic")
    if METADATA_ALIGNMENT_RE.search(text):
        needs.append("metadata_alignment")
    if not evidence_spans and "derived_arithmetic" not in needs:
        needs.append("direct_lookup")
    if evidence_spans and not needs:
        needs.append("direct_lookup")

    return list(dict.fromkeys(needs))


def choose_status(row: dict, claim_values: list[TextSpan], evidence_spans: list[EvidenceSpan]) -> tuple[str, float, str | None]:
    has_tables = bool(row.get("evidence_tables") or row.get("evidence_table_ids"))
    if evidence_spans:
        confidence = 0.82 if has_tables else 0.68
        return "grounded", confidence, None
    if has_tables and claim_values:
        return "partial", 0.48, "Referenced evidence exists, but no claim value matched table text."
    if claim_values:
        return "text_only", 0.36, "No table evidence is available in the pilot input."
    return "ungrounded", 0.12, "No quantitative claim span was extracted."


def audit_flags(
    row: dict,
    claim_values: list[TextSpan],
    evidence_spans: list[EvidenceSpan],
    status: str,
    quality_flags: list[EvidenceQuality],
) -> list[str]:
    flags = []
    if len(claim_values) > 5:
        flags.append("many_claim_values")
    if row.get("evidence_tables") and not evidence_spans:
        flags.append("table_without_value_match")
    if row.get("referenced_labels") and not row.get("evidence_tables"):
        flags.append("referenced_label_without_table")
    if status in {"partial", "ungrounded"}:
        flags.append("manual_review_needed")
    if row.get("benchmark_group") == "M3":
        flags.append("m3_priority")
    flags.extend(quality_flags)
    return flags


def review_priority(status: str, flags: list[str]) -> str:
    if "m3_priority" in flags or status in {"partial", "ungrounded"}:
        return "high"
    if "many_claim_values" in flags or "referenced_label_without_table" in flags:
        return "medium"
    return "low"


def ground_row(row: dict) -> GroundedClaim:
    claim_text = row.get("claim_text") or ""
    claim_spans = extract_claim_spans(claim_text)
    claim_values = [span for span in claim_spans if span.kind == "number"]
    evidence_spans, evidence_cells = match_evidence(row, claim_values)
    status, confidence, failure_reason = choose_status(row, claim_values, evidence_spans)
    quality_flags = evidence_quality_flags(row, claim_values)
    need_flags = verification_need_flags(row, claim_values, evidence_spans, quality_flags)
    flags = audit_flags(row, claim_values, evidence_spans, status, quality_flags)
    relation, comparison = extract_relation(claim_text)
    evidence_tables = row.get("evidence_tables") or []
    first_table = evidence_tables[0] if evidence_tables else {}
    claimed_value = claim_values[0] if claim_values else None

    return GroundedClaim(
        sample_id=row["sample_id"],
        claim_id=row["claim_id"],
        paper_id=row["paper_id"],
        claim_text=claim_text,
        claim_spans=claim_spans,
        metric=extract_metric(claim_text),
        entity=first_match(MODEL_HINT_RE, claim_text),
        model_or_method=first_match(MODEL_HINT_RE, claim_text),
        dataset=extract_dataset(claim_text),
        setting_scope=row.get("section_title"),
        claimed_value=claimed_value,
        claim_values=claim_values,
        unit=claimed_value.unit if claimed_value else None,
        relation=relation,
        comparison=comparison,
        evidence_table_id=first_table.get("table_id"),
        evidence_table_ids=row.get("evidence_table_ids") or [],
        evidence_caption=first_table.get("caption"),
        evidence_cells=evidence_cells,
        evidence_spans=evidence_spans,
        grounding_confidence=confidence,
        grounding_status=status,
        evidence_quality=quality_flags,
        verification_need=need_flags,
        failure_reason=failure_reason,
        source=row.get("source"),
        section_id=row.get("section_id"),
        section_title=row.get("section_title"),
        referenced_labels=row.get("referenced_labels"),
        audit_flags=flags,
    )


def build_audit_row(grounded: GroundedClaim) -> GroundingAuditRow:
    matched_values = []
    for span in grounded.evidence_spans:
        if span.matched_value:
            matched_values.append(span.matched_value)
    matched_values = list(dict.fromkeys(matched_values))
    return GroundingAuditRow(
        sample_id=grounded.sample_id,
        claim_id=grounded.claim_id,
        paper_id=grounded.paper_id,
        grounding_status=grounded.grounding_status,
        grounding_confidence=grounded.grounding_confidence,
        review_priority=review_priority(grounded.grounding_status, grounded.audit_flags),
        audit_flags=grounded.audit_flags,
        evidence_quality=grounded.evidence_quality,
        verification_need=grounded.verification_need,
        failure_reason=grounded.failure_reason,
        claim_text=grounded.claim_text,
        evidence_table_ids=grounded.evidence_table_ids,
        evidence_caption=grounded.evidence_caption,
        matched_values=matched_values,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ground pilot quantitative claims to available evidence.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_GROUNDED_OUTPUT)
    parser.add_argument("--audit-output", type=Path, default=DEFAULT_AUDIT_OUTPUT)
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_jsonl(args.input)
    if args.limit is not None:
        rows = rows[: args.limit]

    grounded = [ground_row(row) for row in rows]
    audits = [build_audit_row(row) for row in grounded]

    write_jsonl(args.output, [row.to_dict() for row in grounded])
    write_jsonl(args.audit_output, [row.to_dict() for row in audits])

    status_counts: dict[str, int] = {}
    for row in grounded:
        status_counts[row.grounding_status] = status_counts.get(row.grounding_status, 0) + 1

    print(f"Wrote {len(grounded)} grounded claims to {args.output}")
    print(f"Wrote {len(audits)} audit rows to {args.audit_output}")
    print(f"Status counts: {dict(sorted(status_counts.items()))}")


if __name__ == "__main__":
    main()
