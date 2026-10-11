# ADR-0015: Incident record

- **Status:** Accepted
- **Date:** 2026-10-07
- **Blueprint sections:** §12, §13, §15, §18, §19, §20, §25, §31, §37

## Context

### What the blueprint requires

- **Definition (§19):** "a bounded set of related findings, grouped as one or more attack sequences".
- **Fields (§19):**

  | Field | Purpose given in §19 |
  |---|---|
  | `incident_id`, `run_id` | Identity and the run that produced it |
  | `title` | Auto-generated; "editable" |
  | `status` | `new`, `triaged`, `investigating`, `confirmed`, `false_positive`, `closed` |
  | `severity`, `confidence` | "Impact if true; likelihood it is real, with the basis for each" |
  | `time_start`, `time_end` | "Bounds from the first and last timeline entry" |
  | `hosts`, `users` | "Affected entities with their roles" |
  | `sequence_ids`, `finding_ids`, `evidence_ids` | "The structure behind the story" |
  | `techniques` | "ATT&CK techniques with tactic, pinned ATT&CK version" |
  | `stages` | "Ordered stage summary used for the report's kill-chain view" |
  | `link_reasons` | "Why findings were joined, so the story can be challenged" |
  | `gaps` | "Unattached findings, missing artefacts, parse-coverage warnings" |
  | `analyst_notes`, `conclusion` | "Human judgement kept separate from machine output" |
  | `provenance` | "Pipeline version, configuration hash, rule-set version" |

- **Exclusion (§19):** `ground_truth_match` lives in the evaluation output, not in the incident record.
- **Status changes (§19, §37):** every status change is logged with who and when. Only status and notes are writable.
- **Config hash (§12):** incidents carry the config hash that produced them.
- **Confidence (§13):** confidence is "low, medium, high". §18 uses the same scale.
- **Stages (§20, §25):** a tactic is stored as the goal of a step; the stage strip reads "credential access, lateral movement, and so on".

### What the blueprint leaves open or contradicts

1. **Value lists:** the incident's confidence values are not restated in §19.
2. **Structures:** the structures of `link_reasons`, `stages`, `analyst_notes`, `conclusion` and `provenance` are not given.
3. **Minimum sizes:** the minimum sizes of most lists are not given.
4. **Title editing:** §19 calls the title "editable", but §37 says only status and notes are writable (matrix decision 10d).

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit decision (2026-10-07 decision sheet, unless noted).
- **[Matrix]**: approved in the Phase 0 decision matrix.
- **[ADR-nnnn]**: set by that accepted ADR.
- **[Derived]**: a decision of this ADR, derived from blueprint wording; the blueprint does not state it.

### Fields, schema version `1.0`

| Field | Type | Basis |
|---|---|---|
| `run_id` | non-empty string | [Blueprint] §19, §31 |
| `schema_version` | `"1.0"` | [Blueprint] §12, §31; [Matrix] 3 |
| `incident_id` | non-empty string | [Blueprint] §19; [Matrix] 14 |
| `title` | string | [Blueprint] §19 |
| `status` | `new`, `triaged`, `investigating`, `confirmed`, `false_positive` or `closed` | [Blueprint] §19 |
| `severity` | `low`, `medium` or `high` | [ADR-0008] |
| `severity_basis` | non-empty string | [Blueprint] §19; [User] F4 |
| `confidence` | `low`, `medium` or `high`, the same type as the finding's | [Blueprint] §13, §19; [User] I1 |
| `confidence_basis` | non-empty string | [Blueprint] §19; [User] F4 |
| `time_start`, `time_end` | UTC timestamps (ADR-0016) | [Blueprint] §19 |
| `hosts` | list of `{name, role}`, can be empty | [Blueprint] §19; [Matrix] 10a; [User] I8 |
| `users` | list of `{name, role}`, can be empty | [Blueprint] §19; [Matrix] 10a; [User] I8 |
| `sequence_ids` | list of strings, at least one | [Blueprint] §19 "one or more attack sequences"; [User] I8 |
| `finding_ids` | list of strings, at least one | [Blueprint] §19 "a bounded set of related findings"; [User] I8 |
| `evidence_ids` | list of strings, can be empty | [Blueprint] §19; [User] I8 |
| `techniques` | list of `{technique_id, tactic, attck_version}`, can be empty | [Blueprint] §19; [Matrix] 10b; [User] I8 |
| `stages` | list of strings, in order, can be empty | [Blueprint] §19, §20, §25; [User] I5, I8 |
| `link_reasons` | list of strings, can be empty | [Blueprint] §19; [User] I4, I8 |
| `gaps` | list of `Gap`, as defined in ADR-0011; can be empty | [ADR-0011]; [User] I3, I8 |
| `analyst_notes` | list of strings, empty by default | [Blueprint] §19; [User] I6 |
| `conclusion` | string, or null; null by default | [Blueprint] §19; [User] I6 |
| `provenance` | `Provenance` (below) | [Blueprint] §19; [User] I7 |

### Sub-models

- **Host and user entry [Matrix] 10a:** `name` (non-empty string) and `role` (free-text string).
- **Technique entry [Matrix] 10b:** `technique_id`, `tactic` and `attck_version`, all non-empty strings. As with the finding (ADR-0014, F5), there is no ATT&CK format or STIX check in version `1.0`.
- **`Provenance` [User] I7:** `pipeline_version`, `config_hash` and `ruleset_version`, all required non-empty strings. These are exactly the three items §19 lists. The hash algorithm is not specified.

### Meanings

- **[User] I5:** `stages` entries are ATT&CK tactic or stage names, in the observed order. There is no structured stage object.
- **[User] I4:** `link_reasons` entries are free text. There is no Link object until the deferred Link schema (D5).
- **[User] I6:** a machine-built incident starts with empty `analyst_notes` and a null `conclusion`. Both are for human judgement only.
- **[User] Key presence (2026-10-11):** "by default" in the table means what a machine-built incident writes (I6). It does not mean the key may be left out. Under ADR-0016 section 5, `analyst_notes` and `conclusion` are always present, written as `[]` and `null` when empty.
- **[Derived] Time order:** a `time_end` earlier than `time_start` is rejected. The blueprint does not state this rule. It is derived from §19, which defines the two fields as the "bounds from the first and last timeline entry".

### Excluded

- **[Blueprint] `ground_truth_match` (§19):** not a field. ADR-0016 rejects unknown fields, so it cannot be added.
- **[Matrix] 10c:** there is no status-history field. The audit log of status and note changes is a separate record, defined in Phase 6.
- **[Matrix] 10e:** only the six status values are checked. Status *transitions* are enforced by the incident manager in Phase 6.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| `link_reasons` as link IDs, or as copies of Link objects | Rejected (I4): depends on the deferred Link schema. |
| `stages` as objects with an order and a tactic | Rejected (I5): the list order already carries the ordering. |
| Notes as objects with author and time | Rejected (I6): that duplicates the separate audit log (§37; matrix 10c). |
| `conclusion` as a fixed list of values | Rejected (I6): that would duplicate `status`. |
| An ATT&CK version inside `Provenance` | Rejected (I7): §19 lists three items, and each technique entry already carries the ATT&CK version. |
| Minimum sizes on every list | Rejected (I8): the blueprint states them only for sequences and findings. |

## Consequences

- An incident fixture needs at least one sequence ID and one finding ID, the provenance, and both bases.
- Changing any structure here later requires a new incident schema version.

## Open questions

1. **Title editing (matrix 10d):** §19 says the title is editable; §37 says only status and notes are writable. Resolved with the API in Phase 9. No effect on the schema.
2. **Status transitions and the audit log:** Phase 6.
3. **`link_reasons` after the Link schema:** whether it should refer to links once the Link schema exists (Phase 5).
4. **`stages` names:** whether they are checked against the pinned ATT&CK version's tactics (later ATT&CK functionality).
5. **Non-empty values:** whether `title`, `role`, and the items in the string lists (`stages`, `link_reasons`, `analyst_notes`) must be non-empty. Not decided.
6. **User identity across schemas:** see ADR-0009, open question 9.

## Amendments

- **2026-10-10, editorial:** the time-order rule is relabelled from `[Blueprint]` to `[Derived]`, because the blueprint does not state it. The rule itself does not change.
- **2026-10-11, key presence:** "by default" for `analyst_notes` and `conclusion` is clarified as what a machine-built incident writes. Both keys are always present (ADR-0016, section 5). No field type changes.
