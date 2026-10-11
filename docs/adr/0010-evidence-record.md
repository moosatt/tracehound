# ADR-0010: Evidence record

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §12, §16, §17, §20, §31

## Context

### What the blueprint requires

- **Contents (§16):** "Each parsed artefact becomes an evidence record: type, source artefact, key or path, values, timestamps, hash, and the finding IDs it relates to with a relation of *confirms*, *contradicts* or *context*."
- **Location (§16):** "Every derived record keeps the artefact hash and the location inside it."
- **Gaps (§16):** "A missing artefact is recorded as a gap, not silence." Gaps are covered in ADR-0011.
- **Memory evidence (§17):** plugin output becomes "the same evidence-record format", carrying host, artefact type, process name, PID, create time, command line, path, connection details and image hash. A memory process is matched by host, image path and create time; "PID alone is never used".
- **Techniques (§20):** "Evidence records inherit techniques from the findings they confirm."
- **Purpose and key fields (§31):** an evidence record is "a forensic or telemetry item that supports or challenges a finding". Its key fields are `evidence_id`, `type`, `source_artifact`, `hash`, `values`, `finding_ids`, `relation`.
- **Envelope (§12, §31):** every record carries `run_id` and `schema_version`.

### The §31 example

```json
{"evidence_id": "evd-0012", "type": "memory_process", "host": "WS01",
 "source_artifact": {"file": "WS01/memory.raw", "sha256": "..."},
 "values": {"process": "proc.exe", "pid": 4120, "create_time": "2026-10-05T10:01:58Z"},
 "finding_ids": ["f-0001"], "relation": "confirms"}
```

### What the blueprint leaves open or contradicts

1. **Relation across several findings:** one `relation` sits beside a list of `finding_ids`. The blueprint does not say whether one artefact may relate differently to different findings, for example confirming one and contradicting another.
2. **Hash:** §31's key fields list `hash` separately, but the example nests it as `source_artifact.sha256`.
3. **Location:** no field name or format is given for the location inside the artefact.
4. **Timestamps:** §16 lists them as a component; the example keeps them inside `values`.
5. **Type:** no list of `type` values exists.
6. **Techniques:** "inherit" (§20) could mean stored or derived.
7. **Links in both directions:** the §31 *finding* example carries `evidence_ids`, and the evidence record carries `finding_ids`.
   - §31 says "*Evidence* attaches to findings with a relation", but does not define how the two lists relate or which one is authoritative.
   - Findings are produced at detection, before evidence records exist (§5, §12), and stages never edit their input (§12). The blueprint does not say how `finding.evidence_ids` is filled.
8. **Artefacts with no finding:** §16 says "Each parsed artefact becomes an evidence record". §31 defines evidence as an item that "supports or challenges a finding". The blueprint does not say whether an evidence record may relate to no finding.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.

### 1. Blueprint requirements adopted as written

- **[Blueprint]** The §31 key fields `finding_ids` and `relation`. `relation` is one of `confirms`, `contradicts`, `context` (§16).
- **[Blueprint]** The artefact hash and the location inside the artefact are kept (§16).
- **[Blueprint]** `run_id` and `schema_version` on every record. Unknown versions are refused (§12, §31).
- **[Blueprint]** Memory evidence uses this same format (§17).

### 2. Following the user's instructions

- **[User]** Version `1.0` follows §31: `finding_ids` (a list) and `relation` (a single value). No relations per finding.
- **[User]** The hash goes in `source_artifact.sha256`, as in the example.
- **[User]** An explicit location field.
- **[User]** Gaps are recorded explicitly, not as evidence records (ADR-0011).
- **[User, revised]** An earlier draft proposed a separate relation for each finding. It was withdrawn in the 2026-10-06 revision and is not part of version `1.0`.

### 3. Proposed implementation decisions (accepted with this ADR)

#### 3.1 Fields, schema version `1.0`

| Field | Type | Basis |
|---|---|---|
| `run_id` | string | [Blueprint] §31 |
| `schema_version` | `"1.0"` | [Blueprint] §12, §31 |
| `config_hash` | non-empty string | [User] ADR-0016 section 6 |
| `evidence_id` | string | [Blueprint] §31 key field |
| `type` | non-empty string | [Blueprint] §16, §31; [Proposed] no fixed list yet |
| `host` | string | [Blueprint] §31 example; §17 |
| `source_artifact` | object: `file` (string), `sha256` (string) | [Blueprint] §31 example; [User] the hash lives here |
| `location` | non-empty string | [Blueprint] §16 requires the location; [User] explicit field; [Proposed] the name and free-text type |
| `values` | object | [Blueprint] §31 example; §17 |
| `finding_ids` | list of strings, at least one, no repeats | [Blueprint] §31; [User] E1 at least one (amendment 2026-10-07); no repeats (accepted with this ADR) |
| `relation` | `confirms`, `contradicts` or `context` | [Blueprint] §16, §31 |

#### 3.2 Meaning of `relation` with several findings

- **[Proposed]** In version `1.0`, the single `relation` value is read as applying to each finding listed in `finding_ids`. The structure holds only one relation value, so it cannot express anything else.
- Whether one evidence record may relate differently to different findings is **not specified by the blueprint and is not decided here**. See open question 1.

#### 3.3 Other proposals

- **[User] E1 (amendment 2026-10-07):** in version `1.0`, at least one finding ID is required, and `relation` stays required.
  - Basis: §31 defines evidence as an item that "supports or challenges a finding".
  - The possible conflict with §16 ("Each parsed artefact becomes an evidence record") for artefacts that match no finding is not resolved by this. It is deferred to the later evidence phase (open question 8).
- **[Proposed]** `source_artifact.sha256` is written as 64 lowercase hexadecimal characters, the standard text form of SHA-256. §31's `hash` key field is realised by this nested field, per the user's instruction.
- **[Proposed]** `location` says where in the artefact the item was found: for example a registry key path, an MFT entry, or the plugin row of a memory image.
- **[Proposed]** Timestamps stay inside `values`, as in the §31 example.
- **[Proposed]** Techniques are not stored, because §31's key fields do not list them.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| A separate relation for each finding within one record | Not adopted for version `1.0`: §31 defines `finding_ids` and one `relation`, and the user ruled it out. Whether such behaviour is needed at all is open question 1. |
| One evidence record per artefact and finding pair | Not adopted for version `1.0`. Whether it is needed is open question 1. |
| A top-level `hash` field | Rejected: the §31 example nests the hash in `source_artifact`, and the user chose that placement. |
| A structured location object in version `1.0` | Deferred: its shape depends on artefact types that are parsed only from Phase 8. |

## Consequences

- In version `1.0`, one evidence record carries one relation for all its findings. Whether, and how, an artefact may relate differently to different findings is open question 1. This ADR does not decide it.
- The Phase 8 evidence linking fills `finding_ids` and `relation`. It may need a new schema version for structured locations, a fixed `type` list or mixed relations.

## Open questions

1. **Mixed relations:** whether one evidence record may relate differently to different findings, for example confirming one and contradicting another. The blueprint does not specify this, and it is not resolved here. If it is needed, the representation is decided then, with a new schema version.
2. **Type values:** the list of `type` values. Decided in Phase 8 with the artefact parsers.
3. **Location structure:** whether `location` gets a structure per artefact type.
4. **Evidence timestamps:** whether they get their own fields with precision labels (§18). §16 lists timestamps; the example keeps them in `values`.
5. **Techniques:** whether inherited techniques (§20) are stored on the record or derived when needed.
6. **`hash` and `sha256`:** §31's key-field list shows `hash`; the example and the user's decision use `source_artifact.sha256`. Recorded here so the difference is visible.
7. **Memory-only findings:** the conflict between §13 and §17 is tracked in ADR-0014 (the `[Matrix] 8` rule and open question 4), deferred to Phase 10.
8. **Unmatched artefacts (narrowed 2026-10-07):** version `1.0` requires at least one finding ID (E1). Still open, for the later evidence phase: what happens to a parsed artefact that matches no finding (§16, "Each parsed artefact becomes an evidence record"). Either it is recorded some other way, or the evidence schema changes in a new version.
9. **Finding and evidence cross-references (resolved 2026-10-07 by ADR-0014, F3):** the version `1.0` Finding has no `evidence_ids`. The link between evidence and findings is carried only by this record's `finding_ids`.

## Amendments

- **2026-10-07, E1:** at least one finding ID is confirmed for version `1.0`, and `relation` stays required (section 3.3, table 3.1). Open question 8 is narrowed to unmatched artefacts in the later evidence phase.
- **2026-10-07, F3 (pointer):** open question 9 is resolved by ADR-0014. No field in this record changes.
- **2026-10-10, editorial:** the `[Proposed]` label and the section 3 heading now record that these decisions were accepted with this ADR. Open question 7 now points to ADR-0014. No decision changes.
- **2026-10-11, configuration hash:** table 3.1 adds `config_hash` (ADR-0016, section 6). Version `1.0` is amended before any model, generated schema or fixture exists, so no new schema version is needed. No other field changes.
