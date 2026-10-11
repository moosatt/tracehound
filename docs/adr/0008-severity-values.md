# ADR-0008: Severity values

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §3, §13, §19, §25, §31

## Context

### What the blueprint requires

- Severity is "impact if the finding is true, from the technique class and the asset" (§13).
- Severity and confidence are separate (§13).
- Incidents carry a severity, with its basis (§19).
- The incident queue is "ordered by severity then confidence" (§25), so severity values must be ordered.
- The value `high` is used: the finding example (§31), the incident rule "a high-severity finding of high confidence" (§19), and the "high-severity incident" in §3.

### What the blueprint leaves open

- The complete set of severity values. Only `high` appears.
- Detection definitions carry a `severity_hint` (§31). Its values are not defined either, but detection definitions are not a Phase 0 schema.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.

### 1. What the blueprint establishes

- **[Blueprint]** Severity is impact if true, and is separate from confidence (§13).
- **[Blueprint]** Severity values are ordered, because the incident queue is sorted by them (§25).
- **[Blueprint]** `high` is a severity value (§3, §19, §31).
- **[Blueprint]** The blueprint does **not** define the complete set of severity values.

### 2. The user's decision

- **[User]** In Phase 0, severity takes exactly one of three values: `low`, `medium`, `high`.
- **[User]** There is no `critical` level.
- **[User]** This is an architectural decision, made because the blueprint defines severity as a concept but not its values.

### 3. Proposed details (accepted with this ADR)

- **[Proposed]** The order is `low` < `medium` < `high`. §25 needs an order; the blueprint does not state one for these three values.
- **[Proposed]** The same value set applies to `finding.severity` (§13, §31) and `incident.severity` (§19).

This ADR does not decide how severity is computed, the format of the severity basis, or the values of `severity_hint`.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| Add `critical` or another level | Rejected by the user: the blueprint does not define it, and adding it would invent a requirement. |
| Free-text severity | Rejected: §25 orders incidents by severity, which needs a closed, ordered set. |
| A numeric score | Rejected: the blueprint uses labels throughout ("high-severity"). A number would suggest more precision than the method has. |
| `low`, `medium`, `high` | **Chosen by the user.** It also mirrors the only three-level scale the blueprint defines (confidence, §13). |

## Consequences

- `low` and `medium` come from the user's decision. The blueprint never uses them as *severity* values.
- Adding, removing or renaming a value changes the finding and incident schemas and needs a new schema version.

## Open questions

- How severity is derived from technique class and asset (§13). Decided in Phases 3 and 6.
- The format of the severity basis on incidents (§19). Resolved by ADR-0015: `severity_basis`, a required non-empty string (F4).
- The values of `severity_hint` on detection definitions (§31). Decided in Phase 3.

## Amendments

- **2026-10-10, editorial:** the `[Proposed]` label and the section 3 heading now record that these details were accepted with this ADR. The severity-basis open question now points to ADR-0015. No decision changes.
