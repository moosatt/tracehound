"""The evidence record, schema version 1.0 (ADR-0010)."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StringConstraints

from tracehound.models.conventions import NonEmptyStr, OpenObject, RecordModel

# ADR-0010 section 3.3: the standard text form of SHA-256.
Sha256Hex = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


def _reject_repeated_ids(ids: list[str]) -> list[str]:
    """Reject a list that names the same finding more than once."""
    if len(set(ids)) != len(ids):
        raise ValueError("finding_ids repeats an ID")
    return ids


class SourceArtifact(RecordModel):
    """The artefact the item was found in, with its SHA-256 in lowercase hex."""

    file: str
    sha256: Sha256Hex


class Evidence(RecordModel):
    """A forensic or telemetry item that supports or challenges findings, version 1.0.

    Record files are read through validate_json_record, which rejects repeated
    keys. Values in values must be JSON values, and non-finite numbers are
    rejected. finding_ids names each finding once, and relation applies to each.
    """

    run_id: NonEmptyStr
    schema_version: Literal["1.0"]
    config_hash: NonEmptyStr
    evidence_id: NonEmptyStr
    type: NonEmptyStr
    host: str
    source_artifact: SourceArtifact
    location: NonEmptyStr
    values: OpenObject
    finding_ids: Annotated[
        list[NonEmptyStr], Field(min_length=1), AfterValidator(_reject_repeated_ids)
    ]
    relation: Literal["confirms", "contradicts", "context"]
