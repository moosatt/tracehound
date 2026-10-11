# ADR-0013: Scenario step details

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §21, §22, §31

## Context

### What the blueprint requires

- **Contents (§21):** "One scenario is one file that states an objective, the techniques it exercises, an ordered list of steps (each pointing to an Atomic test or a Caldera ability by identifier), prerequisites, cleanup, and, before the run, the expected evidence and expected detections."
- **Expectations first (§21):** "Writing the expectation first prevents the evaluation from being shaped by the result."
- **Frameworks (§21):** "Every scenario runs only inside the isolated lab …, from a restored snapshot, using published emulation frameworks (Atomic Red Team for single techniques, Caldera for chains)."
- **Variants (§21):** variants of the same technique are separate runs of the same scenario.
- **Catalogue (§21):** includes S6 "Benign twin: Legitimate administrator actions that resemble attacks, to measure false positives".
- **Benign records (§22):** benign actions are recorded in ground truth with `kind: "benign"`.

### The §21 example

```yaml
scenario: S1-cred-access-to-lateral
objective: Credential access on a workstation followed by lateral movement to a server
attck_version: v19
steps:
  - id: step-1
    technique: T1003.001
    runner: atomic
    ref: "<atomic test id>"
    host: WS01
    expected_evidence: [sysmon-10]
    expected_detection: true
  - id: step-2
    technique: T1021.002
    runner: caldera
    ref: "<ability id>"
    host: WS01 -> SRV01
    expected_evidence: [sysmon-3, security-4624]
    expected_detection: true
variants: [default, renamed-binary, alternate-parameters]
cleanup: restore-snapshot
```

### What the blueprint leaves open

1. **Prerequisites:** required by the prose, but the example has no field for them.
2. **Host field:** `host` holds either one host or `A -> B`, while ground truth uses separate `host` and `target_host` (§22).
3. **Benign steps:** how a step is marked as benign.
4. **Techniques exercised:** the prose lists them as scenario content, but the example has no separate field.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Matrix]**: approved in the Phase 0 decision matrix. This is not blueprint text.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.

### 1. Blueprint requirements adopted as written

- **[Blueprint]** The scenario content listed in §21, and the field names of the §21 example.
- **[Blueprint]** "Every scenario runs … using published emulation frameworks (Atomic Red Team for single techniques, Caldera for chains)" (§21). S6 (benign twin) is listed in the §21 scenario catalogue.
- **[Blueprint]** The §21 example uses the `runner` values `atomic` and `caldera`.
- **[Blueprint]** Expected evidence and expected detections are written before the run.

### 2. Following the user's instructions

- **[User]** `host` stays a single field, holding either one host or `A -> B`. It is not split into `host` and `target_host`.
- **[User]** `runner` is limited to `atomic` or `caldera`, and this applies to every step, **including benign steps**. No new runner value is added for benign steps.
  - The rule is the user's instruction.
  - It is consistent with §21, which says every scenario runs using published emulation frameworks.
  - The blueprint itself does not state a per-step rule for benign steps.
- **[User]** `prerequisites` is free text in a list, with no structured schema.
- **[User]** No new benign-step marker. How benign steps are marked is an open question.
- **[User]** No separate `techniques` field. The techniques a scenario exercises are the set of `steps[].technique`.

### 3. Already approved in the decision matrix

- **[Matrix]** The scenario carries `schema_version` but not `run_id`. A scenario is not part of a run.
- **[Matrix]** Phase 0 scenario fixtures are JSON with the same structure as the YAML. The choice of YAML library is a separate, later decision.

### 4. Proposed implementation decisions (accepted with this ADR)

**Scenario fields, schema version `1.0`:**

| Field | Type | Basis |
|---|---|---|
| `schema_version` | `"1.0"` | [Matrix] |
| `scenario` | string | [Blueprint] §21 example |
| `objective` | string | [Blueprint] §21 example |
| `attck_version` | string | [Blueprint] §21 example |
| `prerequisites` | list of strings | [Blueprint] §21 prose; [User] free text |
| `steps` | list of steps, in order, at least one | [Blueprint] §21; [Proposed] at least one |
| `variants` | list of strings, at least one | [Blueprint] §21 example; [Proposed] at least one |
| `cleanup` | string | [Blueprint] §21 example |

**Step fields:**

| Field | Type | Basis |
|---|---|---|
| `id` | string | [Blueprint] §21 example |
| `technique` | non-empty string | [Blueprint] §21 example; §20 (coverage is measured from the scenario's expected technique); [User] A1(b), non-empty (2026-10-10) |
| `runner` | `atomic` or `caldera` | [Blueprint] §21 example values and frameworks; [User] limited to these two values for every step, including benign steps |
| `ref` | non-empty string | [Blueprint] §21 "by identifier"; [Proposed] non-empty |
| `host` | non-empty string, either one host or `SOURCE -> TARGET` | [Blueprint] §21 example; [User] one field; [Proposed] only non-emptiness is checked |
| `expected_evidence` | list of strings | [Blueprint] §21 example |
| `expected_detection` | boolean | [Blueprint] §21 example |

- **[User] A1(b) (2026-10-10):** a step's `technique` must be non-empty. No format is checked. Basis: scenarios "carry the *expected* technique, which is how coverage is measured" (§20), and a blank value names no technique.
  - This does not decide where the ground-truth `technique` comes from. That stays open (ADR-0012, open question 15).

## Alternatives considered

| Alternative | Outcome |
|---|---|
| Split `host` into `host` and `target_host` now | Rejected for Phase 0: departs from the §21 example, and the user ruled it out. |
| A new runner value for benign steps (for example `manual` or `script`) | Rejected by the user. It is also not in the blueprint, and §21 says every scenario runs using published emulation frameworks. |
| A new benign-step marker in version `1.0` | Not adopted: the blueprint does not require one at this stage. Recorded as an open question. |
| A separate `techniques` field | Rejected: it would duplicate `steps[].technique` and could disagree with it. |
| `prerequisites` as structured objects | Rejected: no structure is given anywhere. |

## Consequences

- Scenario files are validated against this structure. Phase 0 uses JSON fixtures; YAML loading follows the YAML-library decision.
- The Phase 3 recorder turns a scenario step's `host` into the ground-truth `host` and `target_host`, and needs the benign-marking question answered first.

## Open questions

1. **Marking a step as benign:** how a scenario marks a step as benign, so the recorder can write `kind: "benign"` (§22). Candidates, none decided:
   - (a) a `kind` field on each step;
   - (b) a `kind` on the whole scenario;
   - (c) inferred from the scenario's identity.

   Must be decided before the Phase 3 recorder.
2. **`SOURCE -> TARGET` syntax:** the exact form (spacing, arrow, more than two hosts) and how it is parsed.
3. **`expected_evidence` tokens:** their format (for example `sysmon-10`, `security-4624`). Not checked in version `1.0`.
4. **Variants:** whether `variants` must include `default`.
5. **YAML library:** which one, and how scenario files are loaded safely (§37). A separate ADR.
6. **`runner` and `ref` against the ground-truth `activity`:** how a scenario step's `runner` and `ref` (§21) relate to the ground-truth `activity` field (§22, example `caldera ability <id>`). The blueprint gives both but does not specify the mapping, and none is invented here. See ADR-0012, open question 12.

## Amendments

- **2026-10-10, editorial:** the `[Proposed]` label and the section 4 heading now record that these decisions were accepted with this ADR. No decision changes.
- **2026-10-10, A1(b):** a step's `technique` must be a non-empty string (section 4). This tightens scenario schema version `1.0` before any scenario model exists. It does not settle the ground-truth `technique` source (ADR-0012, open question 15).
