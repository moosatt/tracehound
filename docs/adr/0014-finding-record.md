# ADR-0014: Finding record

- **Status:** Accepted
- **Date:** 2026-10-07
- **Blueprint sections:** §12, §13, §17, §20, §22, §31

## Context

### What the blueprint requires

- **Definition (§13):** a finding is "one claim … that cites the exact events behind it". All three detection layers "write the same record".
- **Event references (§13):** "A finding must reference at least one concrete event… No event reference means no finding."
- **Confidence (§13):** "Confidence (low, medium, high): how likely the finding is real."
- **Severity (§13):** "impact if the finding is true". Its values are set by ADR-0008.
- **Corroboration (§13):** "A finding rated high confidence needs corroboration from a second independent source or a forensic artefact."
- **Context (§13):** "Findings are enriched at creation with parent process, command line, user, host role, logon type and whether the same entity has appeared in other findings."
- **Techniques (§20):** findings inherit the technique from the rule or hunt. Technique data is read from the official STIX release, not hard-coded.
- **Matching (§22):** a finding is matched to ground truth by host, technique and the time of the events it cites.
- **Envelope (§12, §31):** every record carries `run_id` and `schema_version`.
- **Key fields (§31):** `finding_id`, `detection_id`, `technique`, `severity`, `confidence`, `entities`, `event_ids`, `rationale`, `created_event_time`.

### The §31 example

```json
{"finding_id": "f-0001", "detection_id": "hunt-cred-store-access", "technique": "T1003.001",
 "severity": "high", "confidence": "high",
 "entities": {"host": "WS01", "user": "alice", "process_guid": "{...}"},
 "event_ids": ["ev-9a31"], "evidence_ids": ["evd-0012"],
 "rationale": "Non-system process opened the credential store with read access; caller path is first-seen on this host."}
```

### What the blueprint leaves open or contradicts

1. **`entities`:** only the example shows its structure.
2. **`created_event_time`:** in the key-field list, but its meaning and type are not given, and the example omits it.
3. **`evidence_ids`:** in the example but not in the key-field list. Findings are written at detection, before any evidence exists, and stages never edit their input (§5, §12).
4. **Confidence basis:** where the basis for confidence is stored on a finding (matrix decision 6 approved one, without a name).
5. **`technique` format:** none is given.
6. **Corroboration rule:** where the high-confidence rule (§13) is enforced.
7. **Memory-only findings:** §17 ("memory-only" findings) conflicts with §13 ("no event reference means no finding").

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit decision (2026-10-07 decision sheet, unless noted).
- **[Matrix]**: approved in the Phase 0 decision matrix.
- **[ADR-nnnn]**: set by that accepted ADR.

### Fields, schema version `1.0`

| Field | Type | Basis |
|---|---|---|
| `run_id` | non-empty string | [Blueprint] §31 |
| `schema_version` | `"1.0"` | [Blueprint] §12, §31; [Matrix] 3 |
| `config_hash` | non-empty string | [User] ADR-0016 section 6 |
| `finding_id` | non-empty string | [Blueprint] §31; [Matrix] 14 |
| `detection_id` | non-empty string | [Blueprint] §31; [Matrix] 14 |
| `technique` | non-empty string | [Blueprint] §31; [User] F5 |
| `severity` | `low`, `medium` or `high` | [ADR-0008] |
| `confidence` | `low`, `medium` or `high` | [Blueprint] §13 |
| `confidence_basis` | non-empty string | [Matrix] 6; [User] F4 |
| `entities` | `FindingEntities` (below) | [Blueprint] §31 example; [User] F1 |
| `event_ids` | list of strings, at least one | [Blueprint] §13; [Matrix] 8 |
| `rationale` | string | [Blueprint] §31 |

**`FindingEntities` [User] F1:**

| Field | Type |
|---|---|
| `host` | non-empty string, required |
| `user` | string, or null |
| `process_guid` | string, or null |

No other entity keys exist in version `1.0`.

### Deviations from §31, recorded explicitly

- **[User] F2:** `created_event_time` is **left out** of version `1.0`, although §31 lists it.
  - Its meaning and type are not given by the blueprint.
  - They are decided in the later detection phase, together with a new schema version.
- **[User] F3:** `evidence_ids` is **left out** of version `1.0`, although the §31 example shows it.
  - §31's key-field list does not include it.
  - Links between evidence and findings are carried only by the evidence record's `finding_ids` (ADR-0010).
  - Going from a finding to its evidence means searching for evidence records that list it.

### Rules not enforced by the version `1.0` schema

- **[User] F5:** `technique` is not checked against a format or against ATT&CK data. Checking against the official STIX data (§20) belongs to the later ATT&CK functionality.
- **[User] F6:** the high-confidence corroboration rule (§13) is not enforced by the schema. The schema cannot tell whether two sources are independent. The rule is to be enforced by the later detection and confidence-scoring logic, and it is recorded here so that it is not lost.
- **[Matrix] 8:** at least one event ID is required, as §13 says. The conflict with memory-only findings (§17) is deferred to Phase 10.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| `entities` as an open object of strings | Rejected (F1): no typing, and any key would be accepted. |
| All three entity keys required | Rejected (F1): not every finding involves a user or a process. |
| `created_event_time` with a meaning defined now | Rejected (F2): it would invent semantics the blueprint does not give. |
| `created_event_time` nullable, with no defined meaning | Rejected (F2): a field with no meaning invites misuse. |
| `evidence_ids` kept as a list that can be empty | Rejected (F3): not in §31's key-field list, and it cannot be filled without rewriting findings. |
| A structured basis object | Rejected (F4): no structure is given anywhere. |
| An ATT&CK ID pattern for `technique` | Rejected for version `1.0` (F5). |

## Consequences

- Fixtures based on the §31 example leave out `evidence_ids` and add `run_id`, `schema_version`, `config_hash` and `confidence_basis`.
- Adding `created_event_time`, structured context or `evidence_ids` later requires a new finding schema version.
- Unknown fields are rejected (ADR-0016).

## Open questions

1. **`created_event_time`:** its meaning and type (later detection phase).
2. **Context enrichment (§13):** where parent process, command line, host role, logon type and "appeared in other findings" are stored (later detection phase).
3. **Corroboration rule (§13):** how it is enforced (later detection and scoring phase).
4. **Memory-only findings (§13 against §17):** Phase 10.
5. **`rationale`:** whether it must be non-empty.
6. **`event_ids`:** whether repeated IDs are rejected.
7. **User identity across schemas:** see ADR-0009, open question 9.
8. **`created_event_time` and the ADR README (added 2026-10-11):** `docs/adr/README.md` says "An ADR never overrides the blueprint." F2 leaves `created_event_time` out of version `1.0`, although §31 lists it as a key field of the finding. The two statements are inconsistent. Not resolved here: whether F2 is read as a blueprint requirement not yet met or as a departure from §31, and whether F2 or the README wording should change. See also open question 1.
