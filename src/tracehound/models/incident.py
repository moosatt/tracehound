"""The incident record, schema version 1.0 (ADR-0015; gap entries ADR-0011)."""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import Field, ValidationInfo, field_validator, model_validator

from tracehound.models.conventions import NonEmptyStr, RecordModel, UtcTimestamp
from tracehound.models.finding import Confidence, Severity


class EntityRole(RecordModel):
    """A host or user the incident affects, with its role."""

    name: NonEmptyStr
    role: str


class TechniqueEntry(RecordModel):
    """An ATT&CK technique with its tactic and the pinned ATT&CK version."""

    technique_id: NonEmptyStr
    tactic: NonEmptyStr
    attck_version: NonEmptyStr


class Gap(RecordModel):
    """A recorded gap; an unattached_finding gap lists at least one finding ID."""

    category: Literal[
        "unattached_finding", "missing_artefact", "parse_coverage_warning"
    ]
    detail: NonEmptyStr
    finding_ids: list[NonEmptyStr]

    @model_validator(mode="after")
    def check_unattached_findings(self) -> Self:
        """Require a finding ID when the gap is an unattached finding."""
        if self.category == "unattached_finding" and not self.finding_ids:
            raise ValueError("an unattached_finding gap lists at least one finding ID")
        return self


class Provenance(RecordModel):
    """What produced the incident: pipeline, configuration hash and rule set."""

    pipeline_version: NonEmptyStr
    config_hash: NonEmptyStr
    ruleset_version: NonEmptyStr


class Incident(RecordModel):
    """A bounded set of related findings grouped as attack sequences, version 1.0.

    Record files are read through validate_json_record, which rejects repeated
    keys. time_end is not earlier than time_start.
    """

    run_id: NonEmptyStr
    schema_version: Literal["1.0"]
    incident_id: NonEmptyStr
    title: str
    status: Literal[
        "new", "triaged", "investigating", "confirmed", "false_positive", "closed"
    ]
    severity: Severity
    severity_basis: NonEmptyStr
    confidence: Confidence
    confidence_basis: NonEmptyStr
    time_start: UtcTimestamp
    time_end: UtcTimestamp
    hosts: list[EntityRole]
    users: list[EntityRole]
    sequence_ids: Annotated[list[NonEmptyStr], Field(min_length=1)]
    finding_ids: Annotated[list[NonEmptyStr], Field(min_length=1)]
    evidence_ids: list[NonEmptyStr]
    techniques: list[TechniqueEntry]
    stages: list[str]
    link_reasons: list[str]
    gaps: list[Gap]
    analyst_notes: list[str]
    conclusion: str | None
    provenance: Provenance

    @field_validator("time_end")
    @classmethod
    def check_time_order(cls, value: datetime, info: ValidationInfo) -> datetime:
        """Reject a time_end earlier than time_start (ADR-0015, time order)."""
        start = info.data.get("time_start")
        if isinstance(start, datetime) and value < start:
            raise ValueError("time_end is earlier than time_start")
        return value
