"""Grounding schema for Retrieve-Ground-Verify pilot artifacts.

The schema is intentionally lightweight and JSONL-friendly. It captures what a
claim says, which evidence was considered, and how strong the current heuristic
grounding is. It is not a verifier and does not use gold labels.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal


GroundingStatus = Literal["grounded", "partial", "text_only", "ungrounded"]
EvidenceKind = Literal["table", "paragraph", "caption"]
EvidenceQuality = Literal[
    "usable_table_text",
    "caption_only_table",
    "value_format_issue",
    "no_table_evidence",
]
VerificationNeed = Literal[
    "direct_lookup",
    "derived_arithmetic",
    "metadata_alignment",
    "table_parse_needed",
    "text_only_check",
]


@dataclass(frozen=True)
class TextSpan:
    """A span in the claim text or an evidence text."""

    text: str
    start: int
    end: int
    kind: str
    value: float | None = None
    unit: str | None = None
    context: str | None = None


@dataclass(frozen=True)
class EvidenceSpan:
    """A localized evidence match within a table, caption, or paragraph."""

    evidence_id: str
    evidence_kind: EvidenceKind
    text: str
    start: int
    end: int
    matched_value: str | None = None
    table_label: str | None = None
    context: str | None = None


@dataclass(frozen=True)
class EvidenceCell:
    """Best-effort table-cell style match extracted from plain table text."""

    table_id: str
    table_label: str | None
    row_index: int | None
    column_index: int | None
    value: str
    row_text: str | None = None
    column_hint: str | None = None


@dataclass(frozen=True)
class GroundedClaim:
    """One grounded quantitative claim for downstream verifier variants."""

    sample_id: str
    claim_id: str
    paper_id: str
    claim_text: str
    claim_spans: list[TextSpan] = field(default_factory=list)
    metric: str | None = None
    entity: str | None = None
    model_or_method: str | None = None
    dataset: str | None = None
    setting_scope: str | None = None
    claimed_value: TextSpan | None = None
    claim_values: list[TextSpan] = field(default_factory=list)
    unit: str | None = None
    relation: str | None = None
    comparison: str | None = None
    evidence_table_id: str | None = None
    evidence_table_ids: list[str] = field(default_factory=list)
    evidence_caption: str | None = None
    evidence_cells: list[EvidenceCell] = field(default_factory=list)
    evidence_spans: list[EvidenceSpan] = field(default_factory=list)
    grounding_confidence: float = 0.0
    grounding_status: GroundingStatus = "ungrounded"
    evidence_quality: list[EvidenceQuality] = field(default_factory=list)
    verification_need: list[VerificationNeed] = field(default_factory=list)
    failure_reason: str | None = None
    grounding_method: str = "heuristic_grounding_v1"
    source: str | None = None
    section_id: str | None = None
    section_title: str | None = None
    referenced_labels: list[str] | None = None
    audit_flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to a JSON-serializable dictionary."""

        return asdict(self)


@dataclass(frozen=True)
class GroundingAuditRow:
    """Compact review row for manual grounding audit."""

    sample_id: str
    claim_id: str
    paper_id: str
    grounding_status: GroundingStatus
    grounding_confidence: float
    review_priority: str
    audit_flags: list[str]
    evidence_quality: list[EvidenceQuality]
    verification_need: list[VerificationNeed]
    failure_reason: str | None
    claim_text: str
    evidence_table_ids: list[str] = field(default_factory=list)
    evidence_caption: str | None = None
    matched_values: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to a JSON-serializable dictionary."""

        return asdict(self)
