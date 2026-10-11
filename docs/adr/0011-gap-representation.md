# ADR-0011: Gap representation

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §12, §15, §16, §19, §25, §36

## Context

### What the blueprint requires

- **Missing artefacts (§16):** "A missing artefact is recorded as a gap, not silence."
- **Evidence stage (§12):** "Missing or unreadable artefacts recorded as gaps."
- **Collection (§12):** a missing channel "is logged in the manifest".
- **Unattached findings (§15):** "findings that remain alone are listed as unattached, so a split attack is visible rather than silent."
- **Incident field (§19):** `gaps` contains "Unattached findings, missing artefacts, parse-coverage warnings".
- **User interface (§25):** analysts "check the gaps: … absent artefacts, parse-coverage warnings, unattached findings on the same hosts". Unattached findings get "a separate tab so nothing is hidden".
- **Forensic test (§36):** "a missing artefact becomes a recorded gap".

### What the blueprint does not specify

- The fields of a gap entry.
- A separate gap record or gap schema. The blueprint names gaps as content of the incident (§19) and as something the evidence stage records (§12), but defines no gap schema.

Decision D5 limits the Phase 0 schemas to event, finding, evidence, incident, ground-truth and scenario records.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.
- **[Provisional]**: a candidate only. Used in the first version of section 3; none remain after the 2026-10-07 amendment.

### 1. Blueprint requirements adopted as written

- **[Blueprint]** Missing and unreadable artefacts, unattached findings and parse-coverage warnings are recorded explicitly as gaps, never silently omitted (§12, §15, §16, §19, §36).
- **[Blueprint]** §19 names three categories for the incident's `gaps` field: unattached findings, missing artefacts and parse-coverage warnings. The blueprint does not say whether this list is exhaustive.

### 2. Phase 0 decision (limited to what the incident needs)

- **[User]** Gaps are represented explicitly. Their exact structure is an ADR decision.
- **[Proposed]** `incident.gaps` is a list of gap entries.
- **[Proposed]** Each entry states its category. In version `1.0` the category values are `unattached_finding`, `missing_artefact` and `parse_coverage_warning`.
  - These names are our snake-case rendering of the three categories §19 names.
  - "Missing" includes "unreadable", as §12 says.
  - Limiting version `1.0` to these three does not claim the §19 list is exhaustive. Whether there are other categories is open question 4. Adding one would need a new schema version.
- **[Proposed]** A gap entry belongs to its incident, so it does not carry its own `run_id` or `schema_version`.

### 3. Gap entry fields (decided 2026-10-07, I3)

The blueprint does not define the fields of a gap entry beyond its category. They were provisional in the first version of this ADR and are now decided by the user (I3):

| Field | Type | Basis |
|---|---|---|
| `category` | `unattached_finding`, `missing_artefact` or `parse_coverage_warning` (section 2) | [Blueprint] §19; [Proposed, accepted] naming |
| `detail` | non-empty string: what is missing or wrong, and why | [User] I3; supports §25, "Read what is missing" |
| `finding_ids` | list of strings. At least one entry when `category` is `unattached_finding`; can be empty otherwise. | [User] I3; supports §15, unattached findings "are listed" |

No other fields exist in version `1.0`. Unknown fields are rejected (ADR-0016).

### 4. Deferred (not part of Phase 0)

- **[Proposed]** A separate gap record, for gaps the evidence stage records before any incident exists (§12). This needs a new schema, which is outside D5. It is decided in Phase 8, together with a D5 amendment.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| A gap as an evidence record (for example a `gap` type) | Rejected: evidence relations (confirms, contradicts, context) cannot express absence, and a missing artefact has no file to hash. |
| Gaps as plain strings with no category | Not proposed: §19 names three categories, and typed categories can be counted and checked. |
| A separate gap schema in Phase 0 | Deferred: outside D5, and the blueprint does not specify one. |
| Gaps only in reports, not in records | Rejected: §16 and §36 require the gap to be *recorded*. |

## Consequences

- The incident schema can list gaps by category, so the §25 "check the gaps" step reads typed data.
- The fields of a gap entry are decided (section 3), so the incident model can use them (ADR-0015).
- Gaps recorded by the evidence stage outside incidents (§12) wait for Phase 8.

## Open questions

1. **Fields of a gap entry (closed 2026-10-07):** decided by I3; see section 3.
2. **Separate gap records:** whether, and in what form, the evidence stage writes them (§12). Decided in Phase 8, with a D5 amendment.
3. **References for missing artefacts:** whether a missing-artefact gap gets structured references to the expected artefact (host, artefact type, path).
4. **Other categories:** whether the §19 list is exhaustive. In particular, whether clock-skew warnings (§18), rule-conversion failures (§12) or missing channels (§12) are gaps. They are not in §19's list, and this ADR does not add them.

## Amendments

- **2026-10-07, I3:** the gap entry fields (`detail`, `finding_ids`) changed from provisional to decided (section 3). Open question 1 is closed.
- **2026-10-10, editorial:** the `[Proposed]` label now records that these decisions were accepted with this ADR. No decision changes.
