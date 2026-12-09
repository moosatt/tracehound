# ADR-0009: Normalised event layout

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §8, §11, §12, §18, §31, §36

## Context

### What the blueprint requires

- **ECS alignment (§8):** the event schema is an "ECS-aligned custom subset". Its stated cost is that it "must document deviations".
- **Timestamps (§11.1):** UTC, ISO 8601, millisecond precision or better, "plus the original value kept".
- **Precision label (§18):** "All times are converted to UTC and stored with their original value and a precision label (`ms`, `s`, `min`, or `unknown`)." "The timeline never invents precision it does not have."
- **Precision test (§36):** "Normalising then serialising a timestamp loses no precision label."
- **Entity keys (§11.2):**
  - host: name and SID
  - user: SID and name
  - process: `ProcessGuid`, with fallback host + PID + start time
  - logon: `LogonId`, scoped to its host
- **Provenance (§11.3):** "One event record per observed fact, with the source event ID, record number and file kept for provenance."
- **Raw field (§11.4):** "Unknown fields are preserved in a raw field, never dropped."
- **Duplicates (§11.5):** "Process creation seen by both Sysmon 1 and Security 4688 is stored once as a process and linked to both source events."
- **Envelope (§12, §31):** every record carries `run_id` and `schema_version`, and unknown schema versions are refused.
- **Key fields (§31):** `event_id`, `ts_utc`, `host`, `user`, `process`, `logon`, `network`, `file`, `registry`, `raw_ref`, `source_event_id`.

### The §31 example

```json
{"event_id": "ev-9a31", "run_id": "run-2026-10-05-a", "schema_version": "1.0",
 "ts_utc": "2026-10-05T10:02:11.450Z", "host": "WS01",
 "event": {"source": "sysmon", "code": 10, "action": "process_access"},
 "user": {"name": "alice", "sid": "S-1-5-21-...-1104"},
 "process": {"guid": "{...}", "name": "proc.exe", "parent_guid": "{...}"},
 "target_process": {"name": "lsass.exe"}, "granted_access": "0x1010",
 "raw_ref": {"file": "WS01/Sysmon.evtx", "record": 20871}}
```

### What the blueprint leaves open or contradicts

1. **Missing timestamp fields:** the example has no original timestamp or precision label. §11.1 requires the original value to be kept, and §18 and §36 describe a precision label.
2. **Events with several sources:** §11.5 requires one event linked to *both* source events. §31 defines one `raw_ref` (a single object in the example) and one top-level `source_event_id`. The blueprint does not say how an event built from several sources is represented.
3. **`source_event_id`:** its meaning and type are not defined.
4. **Raw field:** its name is not given.
5. **ECS names:** the example's names differ from ECS. Examples: `process.guid` and `process.parent_guid` against ECS `process.entity_id` and `process.parent.entity_id`; `host` as a string against ECS `host.name`; `user.sid` against ECS `user.id`.
6. **Host SID:** §11.2 keys a host by name *and* SID, but the example's `host` is a plain name.
7. **Possible overlap:** in the example, `event.code` is `10`, which is also the Sysmon event ID. How it relates to `source_event_id` is not stated.
8. **Which timestamps:** the blueprint does not say whether the original-value and precision-label requirements apply to every timestamp in an event (for example a process start time) or only to the event's own timestamp.
   - §11.1 is the normalisation requirement "One timestamp format".
   - §18's "All times are converted to UTC and stored with their original value and a precision label" appears in the unified-timeline section.
9. **Coarse precision:** §11.1 asks for "millisecond precision or better", while §18 allows `s`, `min` and `unknown` labels. How a value from a coarse source is written in a millisecond format is not stated.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.

### 1. Blueprint requirements adopted as written

- **[Blueprint]** The §31 key-field names are the authority, including `raw_ref` and a top-level `source_event_id`.
- **[Blueprint]** `run_id` and `schema_version` on every record. Unknown `schema_version` values are refused (§12, §31).
- **[Blueprint]** Timestamps are UTC, ISO 8601, "millisecond precision or better, plus the original value kept" (§11.1).
- **[Blueprint]** "All times are converted to UTC and stored with their original value and a precision label (`ms`, `s`, `min`, or `unknown`)" (§18, unified timeline).
- **[Blueprint]** "Normalising then serialising a timestamp loses no precision label" (§36, property-based test).
- **[Blueprint]** The entity keys of §11.2. In particular, a process without a `ProcessGuid` is keyed by host + PID + start time.
- **[Blueprint]** Unknown source fields are preserved in a raw field, never dropped (§11.4).
- **[Blueprint]** Every departure from ECS is documented (§8).

### 2. Following the user's instructions

- **[User]** Use the example's nested objects: `event`, `user`, `process`, `logon`, `network`, `file`, `registry`.
- **[User]** Use ECS-style names where they fit, and document every deviation.
- **[User]** Add `ts_original` and `ts_precision` for the event's timestamp `ts_utc`. Basis: §11.1 (original value kept), and §18 and §36 (precision label). Their scope is limited as described in section 3.3a.
- **[User]** Document the meaning and type of `source_event_id` before implementation. See section 3.3.
- **[User]** Add no top-level fields beyond what the blueprint or the example supports.
- **[User, revised]** An earlier instruction to use a `raw_refs` list was withdrawn in the 2026-10-06 revision. A list of source references is now one candidate under open question 1, not the version `1.0` schema.

### 3. Proposed implementation decisions (accepted with this ADR)

#### 3.1 Naming rule

- **[Proposed]** Names shown in the §31 example are kept exactly.
- **[Proposed]** Fields the example does not show use ECS names where an ECS field fits.

This is our reading of the user's instruction. The other reading, ECS names replacing the example's names, is listed under Alternatives.

#### 3.2 Top-level fields, schema version `1.0`

| Field | Type | Basis |
|---|---|---|
| `run_id` | string | [Blueprint] §31 |
| `schema_version` | `"1.0"` | [Blueprint] §12, §31 |
| `config_hash` | non-empty string | [User] ADR-0016 section 6 |
| `event_id` | string | [Blueprint] §31 key field |
| `ts_utc` | UTC timestamp | [Blueprint] §11.1, §31 |
| `ts_original` | string | [Blueprint] §11.1 (original value kept); [User] added |
| `ts_precision` | `ms`, `s`, `min` or `unknown` | [Blueprint] §18, §36 (precision label); [User] added |
| `host` | string (host name) | [Blueprint] §31 example. See open question 2. |
| `event` | object | [Blueprint] §31 example |
| `user` | object, or null | [Blueprint] §31 |
| `process` | object, or null | [Blueprint] §31 |
| `target_process` | object, or null | [Blueprint] §31 example |
| `granted_access` | string, or null | [Blueprint] §31 example |
| `logon` | object, or null | [Blueprint] §31 key field |
| `network` | object, or null | [Blueprint] §31 key field |
| `file` | object, or null | [Blueprint] §31 key field |
| `registry` | object, or null | [Blueprint] §31 key field |
| `raw_ref` | object: `file` (string), `record` (integer) | [Blueprint] §31 key field and example |
| `source_event_id` | integer | [Blueprint] §31 key field; [Proposed] meaning and type, see 3.3 |
| `raw` | object of source field name to value | [Blueprint] §11.4 requires a raw field; [Proposed] the name `raw` |

- **[Proposed]** An object is null when it does not apply to the event. Its key is still written, with the value `null` (ADR-0016, section 5).
- **[Proposed]** There are no top-level fields other than these.

#### 3.3 `source_event_id`: meaning and type

- **[Proposed] Meaning:** the event ID that the source log assigns to the record. Examples: Sysmon `10`, Security `4624`, System `7045`.
  - **Basis:** §11.3 lists "the source event ID, record number and file" together as provenance. `raw_ref` already holds the file and record number, so `source_event_id` is the remaining item of that list.
- **[Proposed] Type:** integer.
- **[Blueprint] Placement:** top level, as §31 lists it.
- **Alternative meaning considered:** an identifier of the raw-event record (§31 "Raw event"). Not proposed, because `raw_ref` already identifies the raw record by file and record number.
- **Known limitations:**
  - A single value cannot describe an event built from several sources (open question 1).
  - It may duplicate `event.code` (open question 3).

#### 3.3a Timestamp scope

- **[Proposed]** In version `1.0`, `ts_original` and `ts_precision` belong to `ts_utc` only, the event's own timestamp.
- **[Proposed]** Other timestamps, such as `process.start`, are UTC timestamps with no original value or precision label of their own in version `1.0`. This does not claim the blueprint exempts them. Whether they need both is open question 7.
- **[Proposed, implementation interpretation]** `ts_utc` is always written in ISO 8601 with at least millisecond digits, as §11.1 asks ("millisecond precision or better"). When `ts_precision` is coarser than `ms`, readers rely on `ts_precision` and not on the digits.
  - **[User] Amendment 2026-10-07:** greater precision is allowed. When the source value is more precise than a millisecond, `ts_utc` keeps the extra digits, including microseconds. The earlier wording, "with millisecond digits", could be read as limiting `ts_utc` to milliseconds.
  - This combines §11.1 with §18's statement that "the timeline never invents precision it does not have".
  - The blueprint does not state this rule for normalised events (open question 8).

#### 3.4 Nested objects

**[Proposed] Field-selection rule:** a field is included when one of these holds:
- (a) it is shown in the §31 example;
- (b) it is needed for a §11.2 entity key;
- (c) it is a §11 key field that maps naturally to one of the objects §31 lists.

**[User] Nullability (decided 2026-10-11):** the table states whether each field's value may be null. A type that ends in "or null" may be null. Any other type may not be null when its object is present. Every key of a present object is written (ADR-0016, section 5). The `process.guid` rule below adds a condition; it does not change a type.

| Object | Field | Type | Basis | ECS name |
|---|---|---|---|---|
| `event` | `source` | string | §31 example | none (ECS uses `event.provider` or `event.module`) |
| `event` | `code` | integer | §31 example | `event.code` is a keyword (string) in ECS |
| `event` | `action` | string | §31 example | `event.action` |
| `user` | `name` | string | §31 example; §11.2 | `user.name` |
| `user` | `sid` | string, or null | §31 example; §11.2 | `user.id` |
| `process` | `guid` | string, or null | §31 example; §11.2 (ProcessGuid) | `process.entity_id` |
| `process` | `pid` | integer, or null | §11.2 fallback key | `process.pid` |
| `process` | `start` | UTC timestamp, or null | §11.2 fallback key | `process.start` |
| `process` | `name` | string | §31 example | `process.name` |
| `process` | `executable` | string, or null | §11 key field Image | `process.executable` |
| `process` | `command_line` | string, or null | §11 key field CommandLine | `process.command_line` |
| `process` | `parent_guid` | string, or null | §31 example; §11 ParentProcessGuid | `process.parent.entity_id` |
| `target_process` | `name` | string | §31 example | none |
| `target_process` | `executable` | string, or null | §11 key field TargetImage | none |
| `logon` | `id` | string | §11.2 (LogonId) | none (Winlogbeat uses `winlog.logon.id`) |
| `logon` | `type` | integer, or null | §11 key field LogonType | none |
| `logon` | `process_name` | string, or null | §11 key field LogonProcessName | none |
| `logon` | `authentication_package` | string, or null | §11 key field AuthenticationPackageName | none |
| `network` | `source_ip` | string, or null | §11 key field IpAddress | `source.ip` |
| `network` | `source_port` | integer, or null | §11 cross-source "by IP, port" | `source.port` |
| `network` | `destination_ip` | string, or null | §11 key field DestinationIp | `destination.ip` |
| `network` | `destination_port` | integer, or null | §11 key field Port | `destination.port` |
| `file` | `path` | string | §11 key field Path | `file.path` |
| `registry` | `path` | string | §11, §16 | `registry.path` |

- **[Blueprint] Process key (§11.2):** a process is keyed by `ProcessGuid`, with fallback "host + PID + start time".
- **[Proposed] Validation rule derived from that fallback:** `process.guid` may be null only if both `process.pid` and `process.start` are not null. The blueprint states the fallback key, not this validation rule. It is meant to guarantee that the fallback key can always be formed, together with the top-level `host`.
- **[Proposed] Not placed in version `1.0`:** these §11 key fields stay in `raw` until a later schema version gives them a place. They are preserved, not dropped (§11.4):
  - ServiceName, ImagePath
  - ScriptBlockText, ScriptBlockId
  - TicketEncryptionType
  - TargetUserName
  - Hashes
  - ThreatName
  - TaskName, Operation

#### 3.5 Deviations from ECS (documentation required by §8)

| This schema | ECS | Reason |
|---|---|---|
| `ts_utc` | `@timestamp` | Name from the §31 example |
| `ts_original`, `ts_precision` | no equivalent | §11.1, §18 |
| `host` (string) | `host.name` (object) | §31 example |
| `event.source` | `event.provider` or `event.module` | §31 example |
| `event.code` as integer | keyword (string) | §31 example (`10`) |
| `user.sid` | `user.id` | §31 example |
| `process.guid`, `process.parent_guid` | `process.entity_id`, `process.parent.entity_id` | §31 example |
| `target_process` | no direct equivalent | §31 example |
| `granted_access` (top level) | no equivalent | §31 example |
| `logon` object | no equivalent | §31 key field |
| `network.source_ip` and similar | top-level `source` and `destination` objects | §31 lists `network` as the object |
| `raw_ref`, `source_event_id` | no direct equivalent | §31 key fields |
| `raw` | no direct equivalent (`event.original` holds the whole original event) | §11.4 |
| `config_hash` | no equivalent | ADR-0016 section 6 |

## Alternatives considered

| Alternative | Outcome |
|---|---|
| Full ECS names (`host.name`, `process.entity_id`, `source.ip`, …) | Rejected: contradicts the §31 example's names, which are the authority. |
| A flat layout | Rejected: the §31 example uses nested objects. |
| A `raw_refs` list with `source_event_id` and `raw` inside each entry | Not adopted for version `1.0`: §31 defines `raw_ref` and a top-level `source_event_id`. Kept as a candidate under open question 1. |
| `source_event_id` moved off the top level | Not adopted: §31 lists it at the top level. |
| New top-level objects for services, scripts or Kerberos | Rejected: not supported by the blueprint's field list or example. |

## Consequences

- **Single-source events:** version `1.0` represents them completely.
- **Events with several sources (§11.5):** these cannot yet be represented with links to every source.
  - Open question 1 must be resolved, and the schema version raised, before the Phase 2 normaliser implements §11.5 deduplication.
  - Phase 0 fixtures therefore cover single-source events only.
- **Field maps:** the Phase 2 field maps (§43 checklist) map source fields onto this layout. Anything unmapped stays in `raw`.
- **New fields:** adding a field or object requires a new schema version, and stages refuse unknown versions (§12).

## Open questions

1. **Events with several sources (§11.5).** How one event links to every source event it was built from. Candidates, none decided:
   - (a) `raw_ref` and `source_event_id` become aligned lists;
   - (b) a `raw_refs` list whose entries carry `file`, `record`, `source_event_id` and `raw`;
   - (c) one normalised event per source record, plus a separate link between them.

   This also decides how `raw` keeps unmapped fields from several sources apart. **Must be decided before Phase 2 deduplication.**
2. **Host SID:** §11.2 keys hosts by name *and* SID, but the §31 example has `host` as a name string. Version `1.0` follows the example. Whether and how to add the host SID is not decided.
3. **`event.code` and `source_event_id`:** whether they hold the same value, and what both hold for an event built from several sources.
4. **Fields not placed:** where §11 key fields with no object in this version go later. These include services, script blocks, Kerberos tickets, target accounts, Defender detections and scheduled tasks.
5. **User key without a SID:** how the user entity key (§11.2) is formed when a source records no SID.
6. **Mapping logon events:** whether the account in a logon event (for example TargetUserName in 4624) maps to `user`. This is a Phase 2 field-map decision.
7. **Other timestamp fields:** whether timestamps other than `ts_utc` (for example `process.start`) need their own original value and precision label (§11.1, §18). This is not decided, and no rule for mapping them is set.
8. **Coarse values:** how a coarse-precision source value is written in a millisecond format (§11.1 against §18). Section 3.3a records only an implementation interpretation for `ts_utc`.
9. **User identity across schemas:** the user appears in three forms:
   - the normalised event's `user` object (`{name, sid}`, §31 example);
   - the finding's `entities.user` (`"alice"`, §31 finding example);
   - the ground-truth `user` string (`"CORP\\carol"`, §22 example).

   No mapping rule between them is decided. This is open for the Phase 2 field maps and Phase 5 correlation. See also ADR-0012, open question 10.
10. **Blank source identifiers (added 2026-10-10, B3):** identifiers taken from telemetry (`process.guid`, `process.parent_guid`, `logon.id`, `user.sid`, and ADR-0014's `entities.process_guid`) are not covered by the ADR-0016 ID rule. Version `1.0` therefore does not reject a blank string in them.
    - A blank `process.guid` is not `null`, so the section 3.4 fallback rule does not require `process.pid` and `process.start`. Such a record would have no usable process key (§11.2).
    - How blank source identifiers are handled, and how that interacts with the fallback rule, is not decided. Phase 2, with the normaliser.
11. **Precision finer than a millisecond (added 2026-10-15, F1):** the precision labels are `ms`, `s`, `min` and `unknown` (§18), so none states a precision finer than a millisecond, while Windows event-log times carry 100-nanosecond precision and `ts_utc` may keep microseconds (section 3.3a). Which label such a value takes is not decided.
    - The Phase 0 fixture `tests/fixtures/event/valid/fallback_process_key.json` uses `ms`, reading §11.1's "millisecond precision or better". That is a fixture value only: no test asserts what a label means.
    - Decide before the Phase 2 normaliser assigns labels. Related: [ADR-0016] open question 1 and open question 8 above.

## Amendments

- **2026-10-07, `ts_utc` precision:** section 3.3a changed from "with millisecond digits" to "with at least millisecond digits", so `ts_utc` keeps greater precision, including microseconds, when the source value is more precise. Basis: §11.1, "millisecond precision or better". No other decision in this ADR changes.
- **2026-10-10, editorial:** the `[Proposed]` label and the section 3 heading now record that these decisions were accepted with this ADR. No decision changes.
- **2026-10-11, nullability and key presence:** section 3.4's rule contradicted its table. `logon.id`, `file.path` and `registry.path` were typed as not nullable although the rule called them nullable. `user.sid`, `process.guid` and `process.parent_guid` were example fields typed as nullable. The table now governs (option A), and no field type changes. The earlier rule read: "fields shown in the example are required when their object is present. The others are nullable, except where a rule below says otherwise." Key presence follows ADR-0016 section 5 (K1). The `process.guid` rule now says "not null" instead of "present", with the same meaning. Section 3.2 notes that a null object's key is still written.
- **2026-10-11, configuration hash:** section 3.2 adds the top-level field `config_hash` (ADR-0016, section 6), and section 3.5 records it as a departure from ECS. Version `1.0` is amended before any model, generated schema or fixture exists, so no new schema version is needed. No other field changes.
- **2026-10-15, open question 11:** adds the open question on labelling precision finer than a millisecond, raised by the Phase 0 fixtures (decision F1). No decision changes.
