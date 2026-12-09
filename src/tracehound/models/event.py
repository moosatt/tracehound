"""The normalised event record, schema version 1.0 (ADR-0009)."""

from typing import Literal, Self

from pydantic import model_validator

from tracehound.models.conventions import (
    NonEmptyStr,
    OpenObject,
    RecordModel,
    UtcTimestamp,
)


class EventInfo(RecordModel):
    """What the source says the event is: its source, event code and action."""

    source: str
    code: int
    action: str


class User(RecordModel):
    """The user the event names."""

    name: str
    sid: str | None


class Process(RecordModel):
    """The process that acted; guid may be null only when pid and start are both set."""

    guid: str | None
    pid: int | None
    start: UtcTimestamp | None
    name: str
    executable: str | None
    command_line: str | None
    parent_guid: str | None

    @model_validator(mode="after")
    def check_process_key(self) -> Self:
        """Require the fallback key (with the event's host) when guid is null."""
        if self.guid is None and (self.pid is None or self.start is None):
            raise ValueError("process guid is null, so pid and start must both be set")
        return self


class TargetProcess(RecordModel):
    """The process that was acted on."""

    name: str
    executable: str | None


class Logon(RecordModel):
    """The logon session, identified by its logon ID on the event's host."""

    id: str
    type: int | None
    process_name: str | None
    authentication_package: str | None


class Network(RecordModel):
    """The network connection the event records."""

    source_ip: str | None
    source_port: int | None
    destination_ip: str | None
    destination_port: int | None


class File(RecordModel):
    """The file the event concerns."""

    path: str


class Registry(RecordModel):
    """The registry path the event concerns."""

    path: str


class RawRef(RecordModel):
    """Where the source record is: its log file and record number."""

    file: str
    record: int


class NormalisedEvent(RecordModel):
    """One observed fact in the common event schema, version 1.0.

    Record files are read through validate_json_record, which rejects repeated
    keys. Values in raw must be JSON values, and non-finite numbers are rejected.
    """

    run_id: NonEmptyStr
    schema_version: Literal["1.0"]
    config_hash: NonEmptyStr
    event_id: NonEmptyStr
    ts_utc: UtcTimestamp
    ts_original: str
    ts_precision: Literal["ms", "s", "min", "unknown"]
    host: str
    event: EventInfo
    user: User | None
    process: Process | None
    target_process: TargetProcess | None
    granted_access: str | None
    logon: Logon | None
    network: Network | None
    file: File | None
    registry: Registry | None
    raw_ref: RawRef
    source_event_id: int
    raw: OpenObject
