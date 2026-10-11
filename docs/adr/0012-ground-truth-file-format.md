# ADR-0012: Ground-truth file format

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §7, §12, §17, §20, §21, §22, §31, §32

## Context

### What the blueprint requires

- **Phase 0 task (§7, §32):** "Ground-truth format", described as "design only, tested with fixtures".
- **Execution procedure (§21):**
  - Step 3: "Start the ground-truth recorder and write the scenario header."
  - Step 4: "the runner records start time, end time, host, user, command identifier and exit status."
  - Step 5: "Capture memory at the scenario's defined moment, if configured."
- **Repeatability (§21):** "Tool versions and the scenario file are pinned and hashed into the run ID."
- **Memory capture (§17):** "Capture happens at a defined moment in the scenario, recorded in ground truth."
- **Origin and separation (§22):** ground truth is "written by the attack runner, not reconstructed afterwards", "stored separately from telemetry and is never readable by detection or correlation code".
- **Integrity (§22):** "The ground-truth file is hashed with the run, written before analysis starts, and stored in a directory that the analysis process cannot read."
- **Step record (§22):** one record per step. Benign actions "use the same record with `kind: \"benign\"`".
- **Validity (§22):** "A step is *valid* only if the runner reports success and the post-run check finds its expected evidence."
- **Matching (§22):** the matching rules and tolerance ("default 5 seconds") are applied by the evaluator.
- **Envelope (§12, §31):** every record carries `run_id` and `schema_version`, and each file carries a schema version and the run ID.
- **ATT&CK version (§20):** "Every run records the ATT&CK version."

### The ground-truth step record (§22), as shown in the blueprint

The table gives only what the blueprint shows or states: the §22 example values and the directly related statements from §21 and §22. It does not give meanings beyond those.

| Field | What the blueprint shows or states |
|---|---|
| `run_id` | Example `run-2026-10-05-a` |
| `scenario` | Example `S1-cred-access-to-lateral`, the same value as the §21 scenario example's `scenario` |
| `variant` | Example `default`. Variants are separate runs of the same scenario (§21). |
| `step_id` | Example `step-2`, the same value as the §21 scenario step `id` |
| `attack_id` | Example `S1/step-2`. How it is constructed is **not specified** (open question 8). |
| `technique` | Example `T1021.002` |
| `host` | Example `WS01`. The runner records the host (§21, step 4). |
| `target_host` | Example `SRV01` |
| `user` | Example `CORP\carol`. The runner records the user (§21, step 4). |
| `start_utc`, `end_utc` | Example UTC times. The runner records the start and end time (§21, step 4). |
| `activity` | Example `caldera ability <id>`. Its relation to the "command identifier" of §21 step 4 is **not specified** (open question 9). |
| `exit_status` | Example `success`. The runner records the exit status (§21, step 4). Validity depends on success (§22). |
| `expected_evidence` | Example `["sysmon-3", "security-4624"]`. Expected evidence is written before the run (§21). |
| `expected_detection` | Example `true` |
| `validity` | Example `valid`. The values are *valid* and *invalid*, with the validity rule above (§22). |
| `kind` | Example `attack`. Benign actions use `benign` (§22). |

`schema_version` is also required on every record (§31), although the §22 example leaves it out.

### What the blueprint leaves open

1. **File layout:** not specified.
2. **Header fields:** not specified. Only the existence of a "scenario header" is stated (§21, step 3).
3. **Hash of the file itself:** where the ground-truth file's own hash is recorded.
4. **Memory-capture moment:** how it is recorded. Capture happens *after* the header is written (§21, steps 3 and 5).
5. **Run ID:** how tool versions and the scenario file are "hashed into the run ID" (§21).
6. **Value sets:** the list of `exit_status` values, and whether `target_host` may be empty.
7. **Semantics:** how `attack_id` is constructed, and how `activity` relates to the "command identifier" (§21) and to the scenario step's `runner` and `ref` (§21).

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[User]**: the user's explicit instruction.
- **[Matrix]**: approved in the Phase 0 decision matrix. This is not blueprint text.
- **[Proposed]**: proposed while drafting this ADR; not stated in the blueprint or instructed by the user. Approved when this ADR was accepted.
- **[Derived]**: derived by this ADR from blueprint wording or examples; the blueprint does not state it.

### 1. Blueprint requirements adopted as written

- **[Blueprint]** One record per step, with the 17 fields in the table above (`start_utc` and `end_utc` share a row), plus `schema_version` on every record (§31).
- **[Blueprint]** `kind` is `attack` or `benign`. `validity` is `valid` or `invalid`.
- **[Blueprint]** Written by the runner, never reconstructed afterwards. A scenario header is written when the recorder starts (§21, step 3).
- **[Blueprint]** Stored separately from telemetry. Never readable by detection or correlation code, and stored where the analysis process cannot read it. Hashed with the run, and written before analysis starts.
- **[Blueprint]** Matching rules and tolerances are applied by the evaluator. They are not part of ground truth.

### 2. Following the user's instructions

- **[User]** Phase 0 uses JSON Lines: one header record first, then one step record per line.
- **[User]** The header carries scenario identity, tool-version information, and the integrity information the blueprint requires.
- **[User]** The file format is kept separate from the step-record schema. This ADR does not change the step record.
- **[User]** No evaluator fields or tolerances in ground truth.

### 3. Already approved in the decision matrix

- **[Matrix]** `exit_status` is free text. `validity: valid` requires `exit_status: success`, which is the half of the §22 validity rule that a schema can check.
- **[Matrix]** `target_host` may be empty, for single-host steps.
  - **[User] Q2 (2026-10-10):** "empty" is written as `null`. The key is always present, and `""` is not accepted in place of `null`. See section 5.
- **[Matrix]** `technique` is required for benign steps too, because false-positive matching uses the benign record (§22).
- **[Matrix]** `user` is a string, as in the example.

### 4. Proposed implementation decisions (accepted with this ADR)

**The header and the step records are different records.**
- The **step record** is defined by §22, plus `schema_version` (§31).
- The **header record** is our proposal, made to meet the user's JSON Lines instruction and the §21 "scenario header".

**File layout:**
- **[Proposed] Encoding:** UTF-8, one JSON object per line, LF line endings.
- **[Proposed] Line 1:** the header. Required.
- **[Proposed] Lines 2 onward:** step records, zero or more. The header is written before any step runs (§21, step 3), so a run that stops early still leaves a readable file.
- **[Proposed] Telling records apart:** by position. There is no record-type field, which would change the step-record schema.

**[Proposed] Header fields, header schema version `1.0`:**

| Field | Type | Basis |
|---|---|---|
| `schema_version` | `"1.0"` | [Blueprint] §31 every record carries one; §12 each file carries one |
| `run_id` | string | [Blueprint] §12, §31 |
| `scenario` | string | [User] scenario identity; same name as the step field |
| `variant` | string | [User] scenario identity; same name as the step field |
| `scenario_sha256` | string, 64 lowercase hex characters | [User] integrity information; [Blueprint] §21 the scenario file is hashed |
| `tool_versions` | object of tool name to version string | [User] tool-version information; [Blueprint] §21 tool versions are pinned |

- §21 says tool versions and the scenario file are hashed *into the run ID*. Storing them in the header is our decision, made to meet the user's header instruction. It does not define how the run ID is derived (open question 5).
- **[User] G1 (amendment 2026-10-07):** the header's `schema_version` and each step's `schema_version` are **independent**.
  - The header's version identifies the header schema, and with it the file (§12, "each file carries a schema version").
  - Each step is validated against the step schema's own supported versions (matrix decision 3).
  - A step's version does not have to match the header's.

**[Proposed] Consistency rule:** every step's `run_id`, `scenario` and `variant` equal the header's.

### 5. Step record types and empty values ([User] Q2, decided 2026-10-10)

The blueprint gives the step fields only as example values (§22). The types below follow those values and the decisions in sections 1 to 3. A string field must be non-empty only where the table says so.

- **[Derived] Field presence:** every field is present in every step record. The §22 example shows all 17 fields, and section 1 adopts "one record per step, with the 17 fields", but the blueprint does not state separately that every field must be present.
  - ADR-0016 section 5 (2026-10-11) makes field presence a project-wide rule. It requires the same thing for step records.
- **[User] Q2:** for `target_host`, presence is an explicit decision. The key is always present, with `null` for a single-host step (section 3).

| Field | Type | Empty or null rule | Basis |
|---|---|---|---|
| `run_id` | string | non-empty | [Blueprint] §22, §31; [User] Q2; ADR-0016 ID rule |
| `schema_version` | `"1.0"` | — | [Blueprint] §31; [Matrix] 3 |
| `scenario` | string | no non-empty rule | [Blueprint] §22 example; [User] Q2 |
| `variant` | string | no non-empty rule | [Blueprint] §22 example; [User] Q2 |
| `step_id` | string | non-empty; no format | [Blueprint] §22 example; [User] Q2; ADR-0016 ID rule |
| `attack_id` | string | non-empty; no format. How it is constructed is open question 8. | [Blueprint] §22 example; [User] Q2; ADR-0016 ID rule |
| `technique` | string | non-empty; no format | [Blueprint] §22 (matching uses the technique); [Matrix] required for benign steps; [User] Q2 |
| `host` | string | non-empty | [Blueprint] §21 step 4, §22 (matching uses the host); [User] Q2 |
| `target_host` | string, or `null` | Key always present. `null` for a single-host step; `""` is not accepted in place of `null`. | [Blueprint] §22 example; [Matrix] may be empty; [User] Q2 |
| `user` | string | no non-empty rule | [Blueprint] §21 step 4, §22 example; [Matrix] a string; [User] Q2 |
| `start_utc`, `end_utc` | UTC timestamp (ADR-0016) | No ordering rule; see open question 13. | [Blueprint] §21 step 4, §22 |
| `activity` | string | no non-empty rule. Its format is open (open questions 9 and 12). | [Blueprint] §22 example; [User] Q2 |
| `exit_status` | string | no non-empty rule; free text | [Blueprint] §21 step 4; [Matrix] free text; [User] Q2 |
| `expected_evidence` | list of strings | The list may be empty. No rule on its items. | [Blueprint] §21, §22 example; the same type as ADR-0013; [User] Q2 |
| `expected_detection` | boolean | — | [Blueprint] §22 example |
| `validity` | `valid` or `invalid` | — | [Blueprint] §22; [Matrix] `valid` requires `exit_status: success` (section 3) |
| `kind` | `attack` or `benign` | — | [Blueprint] §22 |

- **`validity`:** this section does not change its meaning (§22) or add any rule to it. The only schema check remains the section 3 rule that `valid` requires `exit_status: success`.
- **Empty `expected_evidence`:** the schema accepts an empty list. How the post-run check and the evaluator treat such a step is not decided here (open question 14).
- **Header:** section 4 is unchanged. The header's `run_id` falls under the ADR-0016 ID rule. `tool_versions` gets no new rule (open question 4).

## Alternatives considered

| Alternative | Outcome |
|---|---|
| A single JSON document (a header plus an array of steps) | Rejected: the recorder writes during the run (§21, step 4). A partly written JSON array is invalid, while a partly written JSON Lines file keeps every completed line readable. |
| A record-type field on every line | Rejected: it would change the step-record schema, which is kept separate. |
| Separate header and step files | Rejected: two files to hash and keep together, for no gain. |
| CSV | Rejected: cannot hold the nested values (lists, objects). |
| Matching tolerances inside ground truth | Rejected: they belong to the evaluator (§22). |

## Consequences

- The Phase 3 ground-truth recorder writes this format: the header at start, then one line per step as it completes.
- The evaluator, the only reader (§22), checks every step against the header and refuses unknown versions (§12).
- Phase 0 fixtures are small JSON Lines files: a valid header plus steps, and invalid cases such as a missing header or a step whose `run_id` differs.

## Open questions (Phase 3 unless noted)

1. **Hash of the file:** where it is recorded (§22, "hashed with the run"). A file cannot contain its own hash.
2. **Memory-capture moment:** how it is recorded (§17, §21 step 5). It happens after the header is written, so it cannot go in the header of an append-only file. A third record kind would extend the agreed "header plus steps" layout.
3. **ATT&CK version:** whether the header repeats it (§20). It is already in the scenario file, whose hash is in the header.
4. **`tool_versions` keys:** which tools are listed, and under which names.
5. **Run ID:** how tool versions and the scenario file are hashed into it (§21). Linked to the ID-scheme decision.
6. **`exit_status` values:** the full list. Only `success` is defined.
7. **Storage:** where ground-truth files are stored and with what permissions (§22, a directory the analysis process cannot read).
8. **`attack_id`:** how it is constructed. The only example is `S1/step-2`. It uses `S1`, while the scenario identity is `S1-cred-access-to-lateral`, so it is not simply the scenario identity joined to the step ID.
9. **`activity` and "command identifier":** whether `activity` is the "command identifier" that §21 step 4 says the runner records, and what format it takes.
10. **User identity across schemas:** the ground-truth `user` string (`CORP\carol`), the finding's `entities.user` (`"alice"`, §31) and the normalised event's `user` object (`{name, sid}`, §31) are different forms. No mapping rule is decided. Open for the Phase 2 field maps and Phase 5 correlation. See ADR-0009, open question 9.
11. **Schema versions inside one file (resolved 2026-10-07, G1):** the header's `schema_version` and each step's `schema_version` are independent.
    - The header's version identifies the header schema, and with it the file (§12).
    - Each step is validated against the step schema's own supported versions.
    - A step's version does not have to match the header's.

    See section 4.
12. **`activity` and the scenario step:** how the scenario step's `runner` and `ref` (§21) relate to the ground-truth `activity` (§22, example `caldera ability <id>`). The blueprint does not specify the mapping, and none is invented here. See ADR-0013, open question 6.
13. **Step time order (added 2026-10-10):** whether a step's `end_utc` may be earlier than its `start_utc`. The blueprint gives a start and an end time (§21, step 4) and a "step window" (§22), but states no ordering rule. ADR-0015's incident time-order rule is derived from §19's wording for incidents and does not apply to steps.
14. **Empty `expected_evidence` (added 2026-10-10; Phase 3 recorder and evaluator):** the schema accepts an empty list (section 5). The sources do not settle how such a step is judged:
    - §21, step 7: "Post-run check: the expected evidence exists. Missing expected evidence means the run is marked *invalid*, not *missed*." With an empty list nothing is missing, but the text does not address that case.
    - §22, Validity: "A step is *valid* only if the runner reports success and the post-run check finds its expected evidence. A step that did not run, or left no evidence, is marked *invalid*". One reading has nothing to find in an empty list. Another reads "left no evidence" as making the step invalid. The blueprint does not choose.
    - §23, Evidence completeness ("expected evidence items found" divided by "expected evidence items"): such a step adds nothing to either count. How the metric is aggregated is not stated.
    - Section 3 checks only the `exit_status` half of the validity rule. ADR-0013 sets no minimum for the scenario's `expected_evidence`.

    No pass or fail rule is set here.
15. **Source of the ground-truth `technique` (added 2026-10-10, A1(a); Phase 3 recorder):** where the recorder gets each step's `technique`. Not decided. This ADR does not assume it is copied from the scenario step.
    - §21, step 4 lists what the runner records: start time, end time, host, user, command identifier and exit status. Technique is not on that list.
    - §20: scenarios "carry the *expected* technique, which is how coverage is measured".
    - The §21 scenario example and the §22 ground-truth example both use `T1021.002` for step 2. That is a shared example value, not a stated rule.
    - ADR-0013 requires the scenario step's `technique` to be non-empty (A1(b), 2026-10-10). That decision does not settle this question.

    Candidate sources include copying the scenario step's value and obtaining it another way, for example from the Atomic test or Caldera ability. The blueprint does not choose.
16. **Configuration hash in ground truth (added 2026-10-11; revisit before the ground-truth schema is finalised):** whether ground-truth records carry `config_hash` (ADR-0016, section 6). Not decided, and ground truth carries no `config_hash` until it is.
    - §36 and §42 require the "configuration hash in every output". The ground-truth file is written by the runner (§22), so it can be read as an output.
    - §30's configuration "Includes thresholds, windows and rule selections", which are analysis settings. The runner's recorded inputs are the tool versions and the scenario file, which §21 hashes into the run ID and which the header already records (`tool_versions`, `scenario_sha256`).
    - The file is written before analysis starts (§22), and the same evidence bundle can be analysed again later, for example by CI attack-replay tests (§36). Which configuration's hash it would carry is not stated.
    - It must be revisited before the ground-truth schema is finalised. Adding the field after the ground-truth models exist would need a new header or step schema version.

## Amendments

- **2026-10-07, G1:** the header and step `schema_version` values are independent (section 4). Open question 11 is resolved.
- **2026-10-10, editorial:** the `[Proposed]` label and the section 4 heading now record that these decisions were accepted with this ADR. No decision changes.
- **2026-10-10, Q2:** section 5 adds the step-record types and empty-value rules. Section 3 records that an empty `target_host` is written as `null`. Open questions 13 (step time order) and 14 (empty `expected_evidence`) are added. No existing decision changes, and `validity` keeps its meaning.
- **2026-10-10, A1(a):** open question 15 (source of the ground-truth `technique`) is added. Nothing is decided.
- **2026-10-11:** a pointer to ADR-0016 section 5 (key presence) is added under section 5's field-presence statement. No decision changes.
- **2026-10-11:** open question 16 (configuration hash in ground truth) is added. Nothing is decided, and no field changes.
