# ADR-0016: Model conventions

- **Status:** Accepted
- **Date:** 2026-10-07
- **Blueprint sections:** §11, §12, §18, §19, §22, §30, §31, §36, §37, §42

## Context

### What the blueprint requires

- **Envelope (§12, §31):** "Each file carries a schema version and the run ID. A stage refuses input with an unknown schema version, rather than guessing." "Every record carries `run_id` and `schema_version`."
- **Fail-safe (§37):** "On any parse error, hash mismatch or unknown schema version, the pipeline stops and reports, rather than continuing with partial or altered data."
- **Timestamps (§11.1):** "One timestamp format: UTC, ISO 8601, millisecond precision or better, plus the original value kept."
- **Conversion (§18):** "All times are converted to UTC". That conversion belongs to normalisation, a later phase.
- **Exclusion (§19):** `ground_truth_match` must not appear in the incident record.
- **Examples (§22, §31):** timestamps are written like `2026-10-05T10:05:38.900Z`.

### What the blueprint leaves open

1. **Timestamp format:** how timestamps other than the event's `ts_utc` are formatted.
2. **Unknown fields:** what a model does with fields it does not know.
3. **Immutability:** whether in-memory records are immutable. §12's "never editing its input" concerns files.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit decision. T1, C1 and C2 come from the 2026-10-07 decision sheet. Q3 (section 4, scope of the ID rule) was decided on 2026-10-10. K1 (section 5, key presence) and the configuration hash (section 6) were decided on 2026-10-11. The rules for values in open objects (section 2) were decided on 2026-10-14. A rule that this ADR only restates from another accepted ADR cites that ADR instead (for example `detection_id`, ADR-0014).
- **[Matrix]**: approved in the Phase 0 decision matrix.
- **[D4]**: decision D4 in CLAUDE.md.

### 1. Timestamps [User] T1

**Applies to:** every timestamp field in every model, including:
- the event's `ts_utc` and `process.start`;
- the ground-truth `start_utc` and `end_utc`;
- the incident's `time_start` and `time_end`.

**Not affected:**
- `ts_original`, which is a string;
- timestamps inside open objects such as evidence `values` (see ADR-0010, open question 4).

**Accepted input:**
- Timezone-aware UTC only. The offset must be zero, written as `Z` or `+00:00`.
- Naive timestamps are rejected at the model boundary.
- Timestamps with a non-zero offset are rejected at the model boundary.
- Models do not convert. Converting to UTC is normalisation (§18), a later phase.

**Output format:**
- ISO 8601 ending in `Z`.
- Millisecond digits (for example `10:05:38.900Z`).
- Microsecond digits only when the value is more precise than a millisecond.

### 2. Unknown fields [User] C1

- Every model rejects fields it does not define. Unknown fields are never silently discarded.
- Every generated JSON Schema states `additionalProperties: false` for those models.
- This also keeps `ground_truth_match` out of the incident (§19).
- **Not covered:** fields that an accepted ADR defines as open objects keep their open contents. These are:
  - the event's `raw` (ADR-0009);
  - the evidence `values` (ADR-0010);
  - the ground-truth header's `tool_versions` (ADR-0012).
- **Open-object values [User] (decided 2026-10-14):** an open object accepts any keys, but each value inside it must be a JSON value: a string, a finite number, `true`, `false`, `null`, or a list or object of such values, at any depth.
  - A value that is not a JSON value is rejected, never converted. This concerns records built in memory, for example a `tuple`, `set`, `datetime`, `Decimal` or `bytes` value.
  - A non-finite number is rejected, never written: NaN, Infinity or -Infinity, including a JSON number too large for a floating-point value, such as `1e400`, which is read as infinity.
  - Finite JSON values are kept unchanged.
  - These rules apply to all three open objects above.
- **Basis:** [Blueprint] §11.4, "Unknown fields are preserved in a raw field, never dropped", and §37, "rather than continuing with partial or altered data". The blueprint does not state rules for the values in open objects; these are a project decision. A read-only probe of the locked Pydantic (2.14.0, 2026-10-14) found that, without them, non-finite numbers are accepted and written as `null`, and an untyped value accepts Python-only values and changes them when written (for example a `set` to a list, a `datetime` to text).

### 3. Mutability [User] C2

- Phase 0 records are **not** frozen. Models stay mutable unless a later phase establishes a need.

### 4. Conventions already approved, recorded here together

| Convention | Basis |
|---|---|
| Each schema has its own `schema_version`, starting at `"1.0"`. Only explicitly supported versions are accepted; any other is refused. | [Matrix] 3; [Blueprint] §12, §37 |
| `run_id` and `schema_version` are on every record. The scenario carries `schema_version` only, because a scenario is not part of a run. | [Matrix] 4; [Blueprint] §31 |
| IDs are non-empty strings, with no enforced pattern. The ID scheme is decided when IDs are first generated. | [Matrix] 14 |
| Pydantic models are the source of truth. The files in `docs/schemas/` are JSON Schema generated from them and never edited by hand. A test fails if a generated file differs from the models. | [D4] |
| Fixtures are validated through the Pydantic models, plus that generated-file check. | [Matrix] 13 |
| The ground-truth models live in `src/tracehound/models/`. | [Matrix] 12 |
| Phase 0 scenario fixtures are JSON. | [Matrix] 2b |

#### Scope of the ID rule ([User] Q3, decided 2026-10-10)

**Definition:** an ID is a value TraceHound assigns to identify a run or a record, or a reference to one. The ID rule in the table above applies to it: a non-empty string with no enforced pattern.

**Fields covered:**

| Record (ADR) | Single ID fields | Lists of IDs (each entry is an ID) | List minimum (set by that ADR, unchanged) | Other list rules (set by that ADR, unchanged) |
|---|---|---|---|---|
| Normalised event (ADR-0009) | `run_id`, `event_id` | — | — | — |
| Finding (ADR-0014) | `run_id`, `finding_id`, `detection_id` | `event_ids` | at least one | — |
| Evidence (ADR-0010) | `run_id`, `evidence_id` | `finding_ids` | at least one | no repeats |
| Gap entry (ADR-0011) | — | `finding_ids` | at least one when `category` is `unattached_finding`; otherwise can be empty | — |
| Incident (ADR-0015) | `run_id`, `incident_id` | `sequence_ids`, `finding_ids`, `evidence_ids` | at least one; at least one; can be empty | — |
| Ground-truth header (ADR-0012) | `run_id` | — | — | — |
| Ground-truth step (ADR-0012) | `run_id`, `step_id`, `attack_id` | — | — | — |
| Scenario step (ADR-0013) | `id` | — | — | — |

- **`detection_id` (B1):** ADR-0014 already defines it as a non-empty string ([Matrix] 14). Listing it here confirms that; it is not a new decision.
- **`attack_id` (B2):** non-empty, with no format. How it is constructed stays open (ADR-0012, open question 8).
- Where another ADR gives an ID field's type as "string", this rule makes it non-empty. Those ADRs are not reworded.

**Not covered (B3).** These fields keep the rules of the ADR that defines them:

| Field | Reason | Rule |
|---|---|---|
| `source_event_id`, `raw_ref.record` | Numbers assigned by the source log | integer (ADR-0009) |
| `process.guid`, `process.parent_guid`, `logon.id`, `user.sid`, `entities.process_guid` | Values taken from source telemetry (§11.2) | As set in ADR-0009 and ADR-0014; see ADR-0009, open question 10 |
| `technique`, `technique_id`, `attck_version` | ATT&CK identifiers | As set in ADR-0012, ADR-0013, ADR-0014 and ADR-0015 |
| Ground-truth `scenario` and `variant`; the scenario file's `scenario` and the entries of its `variants` | Scenario identity names | Ground truth: string (ADR-0012 section 5). Scenario file: `scenario` is a string, and `variants` is a list of strings with at least one entry (ADR-0013). |
| `ref` | Atomic Red Team or Caldera identifier | non-empty string (ADR-0013) |

**Uniqueness (B4).** These rules apply to each value on its own. They do not make an ID unique within a file or across records. See open question 3.

### 5. Key presence [User] K1 (decided 2026-10-11)

- Every field a model defines is present in every serialised record. This includes the fields of every nested object that is present.
- A value that may be null is written as `null`. A missing key is rejected; it is never read as `null`.
- An empty list is written as `[]`.
- Whether a value may be null, and whether a list may be empty, is set by the ADR that defines the field. This section changes no field type.
- With section 2, a record has exactly the keys its model defines.
- Open objects (section 2) are not affected. The rule covers the keys a model defines, not the keys inside `raw`, `values` or `tool_versions`.
- **Basis:** a project decision, not a blueprint requirement. The blueprint states no rule for missing keys, and its examples differ. The §18 timeline example writes `"process_guid": null` and the §22 step example shows every field. The §31 event example leaves out objects that do not apply; under this rule they are written as `null`.

### 6. Configuration hash [User] (decided 2026-10-11)

- **[Blueprint]** "configuration hash in every output" (§36, item 4; §42). "Incidents carry the config hash that produced them" (§12). The blueprint does not say whether "output" means a record or a file.
- **[User] Per-record placement:** a project interpretation of "every output", not the blueprint's wording. It follows the way `run_id` and `schema_version` are carried on every record (§31).
  - The normalised event, the finding and the evidence record each have a required top-level `config_hash` (ADR-0009, ADR-0014, ADR-0010).
  - The incident keeps `provenance.config_hash` (ADR-0015) and gets no second field.
- `config_hash` is a non-empty string: the hash of the configuration that produced the record, following §12's wording for incidents. The hash algorithm, its text form and what exactly is hashed are not decided (open question 4).
- **[User] Scenario file excluded:** a project decision, not a blueprint requirement. The scenario is an input written before the run, and it carries no `run_id` of its own (section 4).
- **Not decided:** whether ground-truth records carry it (ADR-0012, open question 16).
- **Not covered:** gap entries, which belong to their incident (ADR-0011).

## Alternatives considered

| Alternative | Outcome |
|---|---|
| Constrain only `ts_utc` | Rejected (T1): other fields would differ from it and from the blueprint's examples. |
| Convert non-UTC input inside the models | Rejected (T1): conversion is normalisation (§18). Silent conversion at the model boundary would alter data (§37). |
| Always write microseconds | Rejected (T1): differs from every blueprint example. |
| Ignore unknown fields (Pydantic's default) | Rejected (C1): silently discards data (§37). |
| Allow and keep unknown fields | Rejected (C1): would admit fields such as `ground_truth_match` into an incident (§19). |
| Frozen records | Rejected for Phase 0 (C2): not required by the blueprint. |
| Nullable fields may be left out and read as `null` (K2) | Rejected (K1): one record would have two valid encodings, and it conflicts with ADR-0012's decision that the `target_host` key is always present. |
| Open-object values: any Python value | Rejected: Python-only values are changed when written, for example a `set` to a list or a `datetime` to text (probe). |
| Open-object values: non-finite numbers accepted | Rejected: they are written as `null`, which alters the value (§37; probe). |
| Open-object values: non-finite numbers written as strings, or as `NaN` and `Infinity` literals | Rejected: strings change the value's type, and the literals are not valid JSON. |
| Open-object values: rules decided separately for each open object | Rejected: the three open objects would follow different rules for the same kind of value. |

## Consequences

- All models share one timestamp type and one strict setting for unknown fields.
- Fixtures with naive, non-UTC or unknown-field data must fail validation.
- Pydantic's default datetime output differs from this format, so the shared timestamp type needs its own output format.
- The generated JSON Schema lists every defined field in `required`. A nullable field's type also allows `null`. No field has a default that would let its key be left out (section 5).
- The three open objects share one type, which applies the rules on their values (section 2).
- A source value that cannot be stored as such a value is converted explicitly by the Phase 2 normaliser, or reported. How is decided with the normaliser (§12, parse-coverage report).

## Open questions

1. **Precision finer than microseconds:** how source values more precise than a microsecond are handled. Windows event-log times can carry 100-nanosecond precision, and a Python `datetime` holds at most microseconds. `ts_original` keeps the source value. Decided in Phase 2, with normalisation.
2. **ADR-0009 wording (resolved 2026-10-07):** ADR-0009 §3.3a said `ts_utc` is written "with millisecond digits", while this ADR adds microsecond digits when a value is more precise than a millisecond. ADR-0009 was amended on 2026-10-07 to "with at least millisecond digits", which allows that greater precision (§11.1). See ADR-0009, Amendments.
3. **ID uniqueness (added 2026-10-10, B4):** whether, and where, IDs must be unique across records. For example, two events in one file could share an `event_id`. The models do not check this, and the ID rule in section 4 does not imply it. Deferred to the stages that write those files. Repeated entries within one list are a separate question, handled by each ADR (for example ADR-0010 forbids them; ADR-0014, open question 6).
4. **Configuration hash format (added 2026-10-11):** the hash algorithm, its text form, and what is hashed (the configuration file's bytes or a normalised form of it) (§30, "hashed into every run"). No format is set here. Decided with the configuration loader. ADR-0015 also leaves the algorithm of `provenance.config_hash` unspecified.

## Amendments

- **2026-10-10, Q3:** section 4 adds the definition of an ID and the fields the ID rule covers and does not cover. Open question 3 (uniqueness) is added. No existing rule changes.
- **2026-10-11, K1:** section 5 adds the key-presence rule. No field type changes.
- **2026-10-11, configuration hash:** section 6 places the configuration hash on each record, as a project interpretation of §36 and §42, and excludes the scenario file. Open question 4 is added. ADR-0009, ADR-0010 and ADR-0014 gain a `config_hash` field. ADR-0015 is unchanged.
- **2026-10-14, open-object values:** section 2 adds rules for the values inside open objects: JSON values only, and no non-finite numbers. Alternatives gain four rows and Consequences two bullets. No existing rule changes. ADR-0009, ADR-0010 and ADR-0012, which define the open objects, are not amended.
