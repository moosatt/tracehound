# ADR-0018: JSON Schema generation

- **Status:** Accepted
- **Date:** 2026-10-11
- **Blueprint sections:** §11, §12, §30, §32, §37, §40, §43

## Context

### What the blueprint requires

- **Location (§30):** the repository layout has `docs/schemas/` for "event, finding, evidence, incident, ground-truth schemas", and `src/tracehound/models/` for "Pydantic schemas". The package directory for ground truth is `src/tracehound/groundtruth/`.
- **Phase 0 (§32):** the deliverables include "Schemas in `docs/schemas/`", the tests are "Schema validation tests", and the definition of done includes "Fixtures validate against every schema".
- **Versions (§12):** "Each file carries a schema version and the run ID. A stage refuses input with an unknown schema version, rather than guessing."
- **Checklist (§43):** "Event schema documented and versioned".
- **Simplicity (§40):** "add abstraction only on the second use"; "every new dependency needs an architecture decision record".
- The blueprint does not say in what format the files in `docs/schemas/` are written. It does not mention JSON Schema.

### Decisions this depends on

- **D4 (CLAUDE.md):** Pydantic models are the source of truth for schemas. The files in `docs/schemas/` are JSON Schema generated from the models and are never edited by hand. A test fails if a generated file differs from the models.
- **D5 (CLAUDE.md):** the Phase 0 schemas cover event, finding, evidence, incident, ground-truth and scenario records.
- **D7 (CLAUDE.md):** "Every command uses `--locked`, so a stale lock fails instead of re-resolving."
- **ADR-0016:** each schema has its own `schema_version` (section 4); fixtures are validated through the Pydantic models plus the generated-file check ([Matrix] 13, section 4); timestamps have their own output format (T1, section 1); models reject unknown fields (C1, section 2); every defined key is present (K1, section 5).
- **ADR-0012:** a ground-truth file is JSON Lines, with a header record on line 1 and step records after it. The header and the step are different records.
- **ADR-0013:** a scenario is one record, with its steps nested. Phase 0 scenario fixtures are JSON with the same structure as the later YAML ([Matrix]).
- **ADR-0011:** gap entries are part of the incident record. Whether separate gap records are written later is its open question 2.
- **ADR-0017:** Pydantic 2.14.0 is locked. An upgrade that changes the generated JSON Schema makes the D4 test fail until the schemas are regenerated and reviewed.

### What D4 leaves open

D4 says that the schemas are generated and checked, but not how: the file names, the generation mode, the entry point, the output format, the schema metadata, the handling of nested models, or exactly what the test compares.

### Behaviour of the locked Pydantic version (2.14.0, checked in its source)

- `model_json_schema()` generates in validation mode unless told otherwise. A serialization mode also exists, and the two can differ, for example when a type has its own output format.
- Pydantic declares its output dialect as JSON Schema draft 2020-12 (`schema_dialect`), but does not write a `$schema` key.
- Nested models are placed under `$defs` in the same document.
- Key order: Pydantic sorts the keys of each object in the generated schema with Python's `sorted()`, which orders by code point, recursively. It does not sort an object held under a key named `properties` or `default`, including objects inside a list held under such a key; those keep their generated order, which for `properties` is the order in which the fields are defined. Lists keep their order. The order is therefore deterministic for given models and a given Pydantic version.

### Probe of the locked Pydantic (2026-10-11)

A read-only probe validated minimal models with Pydantic 2.14.0 and pydantic-core 2.50.0, under lax and strict validation, in JSON mode (`model_validate_json`) and Python-object mode (`model_validate`). The probe script is not part of the repository. Results:

| Input | Lax, JSON and Python | Strict, JSON | Strict, Python |
|---|---|---|---|
| Integer field: `"10"`, `10.0`, `true` | Accepted, as `10`, `10` and `1` | Rejected | Rejected |
| Boolean field: `"yes"`, `"1"`, `1` | Accepted, each as `true` | Rejected | Rejected |
| Datetime field: `1728122531`, `1728122531.45` | Accepted, as UTC datetimes | Rejected | Rejected |
| Datetime field: `"1728122531"` | Accepted, as a UTC datetime | Accepted, as a UTC datetime | Rejected |
| Datetime field: `"2026-10-05T10:02:11.450Z"` | Accepted | Accepted | Rejected |
| Datetime field: a timezone-aware `datetime` object | Accepted (Python mode; not representable in JSON) | Not representable in JSON | Accepted |

## Decision

Labels used in this ADR:
- **[Blueprint]**: stated in the blueprint.
- **[D4], [D5], [D7]**: decisions in CLAUDE.md.
- **[ADR-nnnn]**: set by that accepted ADR.
- **[Matrix]**: approved in the Phase 0 decision matrix, as recorded in an accepted ADR. This is not blueprint text.
- **[User]**: the user's decision of 2026-10-11 on questions G1 to G7 and on open question 1 (section V), and of 2026-10-12 and 2026-10-14 on open question 6 (section V, amendment). These are proposed project decisions, not blueprint requirements. They take effect when this ADR is accepted; the decisions on open question 6 take effect with their amendment. The user's decisions of 2026-10-14 on reading record files and on the rules the schemas cannot express (section V, amendment) take effect with that amendment. The user's decisions of 2026-10-14 on the timestamp type's build approach (section V) and the generator module (G3) are recorded by the amendment of 2026-10-15.
- **[Derived]**: inferred by this ADR from the sources above. It is not stated explicitly in the blueprint, in an accepted ADR or in the user's decisions. It takes effect when this ADR is accepted, or, if added by an amendment, with that amendment.

### G1. File names and layout

- **[User]** One file per record model, flat in `docs/schemas/`, named `<record>.schema.json`.
- **[User]** The ground-truth records use the prefix `ground-truth`.
- **[Derived]** Record names are lowercase words joined by hyphens. This generalises the `ground-truth` prefix and the names in the table below.
- **[User]** No version number in file names. Versioned names are introduced only when a second supported version of a schema is needed (open question 3).
- **[Derived]** Each file records its version as the allowed value of `schema_version`. In Phase 0 every schema allows only `"1.0"` ([ADR-0009], [ADR-0010], [ADR-0012], [ADR-0013], [ADR-0014], [ADR-0015]). Each schema has its own version, and only explicitly supported versions are accepted ([ADR-0016] section 4), so a schema may need to allow several values once more than one version is supported.
- **[User]** The file names follow §30's `docs/schemas/` wording, "ground-truth". The package directory `src/tracehound/groundtruth/` (§30) keeps its own name. Neither name is changed.
- **[D5], [User]** Phase 0 files: one for each D5 schema, with ground truth split into its two records ([ADR-0012]):

| File | Record | Basis for the name |
|---|---|---|
| `event.schema.json` | Normalised event ([ADR-0009]) | [Blueprint] §30 "event"; [User] G1 |
| `finding.schema.json` | Finding ([ADR-0014]) | [Blueprint] §30 "finding"; [Derived] from the G1 rule |
| `evidence.schema.json` | Evidence record ([ADR-0010]) | [Blueprint] §30 "evidence"; [Derived] from the G1 rule |
| `incident.schema.json` | Incident, including its gap entries ([ADR-0015], [ADR-0011]) | [Blueprint] §30 "incident"; [Derived] from the G1 rule |
| `ground-truth-header.schema.json` | Ground-truth header ([ADR-0012]) | [Blueprint] §30 "ground-truth"; [User] G1 |
| `ground-truth-step.schema.json` | Ground-truth step ([ADR-0012]) | [Blueprint] §30 "ground-truth"; [User] G1 |
| `scenario.schema.json` | Scenario ([ADR-0013]) | [D5] "scenario"; [Derived] from the G1 rule |

- **[Derived] Scenario name:** §30 does not list a scenario schema; D5 adds it. The name `scenario` is the record name used by D5 and ADR-0013, written under the same `<record>.schema.json` rule. The file describes the scenario's structure. It does not decide the YAML library or how scenario files are loaded ([ADR-0013] open question 5).

### G2. Generation mode

- **[User]** Schemas are generated in validation mode.
- **[User]** A test checks that serialization mode produces the same schema for every record model. This covers in particular the timestamp type of [ADR-0016] T1, whose output format differs from Pydantic's default ([ADR-0016] Consequences).
- **[Derived]** If the two modes differ, the test fails. How a model is made to agree is decided when it is implemented, not here.

### G3. Generator entry point

- **[User]** A generator module inside the `tracehound` package.
- **[User]** One shared pure function is used by both the writer, which writes the files, and the sync test (G7).
- **[Derived]** It returns every schema file's name and contents, which the G7 byte comparison and file-set check need.
- **[User]** The module is `tracehound.models.generate_schemas` (decided 2026-10-14 with the first model, resolving open question 2).
- **[Derived]** The regeneration command is `uv run --locked python -m tracehound.models.generate_schemas`, run from the repository root: the G3 module run through uv with `--locked` ([D7]). It writes into `docs/schemas/` and never deletes files; the G7 test reports any extra file.
- **[User]** A CLI subcommand or a Makefile target may be considered later (open question 4).

### G4. Output format

- **[User]** Two-space indentation.
- **[User]** Keys keep the order Pydantic produces (Context). They are not re-sorted. The only addition is the `$schema` key (G5), placed first.
- **[User]** `ensure_ascii=False`.
- **[User]** Encoded as UTF-8 without a byte-order mark (BOM).
- **[User]** LF line endings and exactly one final newline.
- **[Derived]** The repository requires LF (`.gitattributes`), so the writer sets the line ending explicitly instead of relying on the platform default.
- **[User]** No post-processing of Pydantic's output apart from the `$schema` key (G5).

### G5. Schema metadata

- **[User]** Every file has `"$schema": "https://json-schema.org/draft/2020-12/schema"` as its first top-level key.
- **[User]** No `$id` until a stable public URL exists (open question 5).

### G6. Nested models

- **[User]** Each file is self-contained. Nested models are placed under Pydantic's `$defs` in the same file.
- **[User]** No references between files, and no combined schema for several records.
- **[ADR-0011]** Gap entries are part of the incident record.
- **[User]** In Phase 0, gap entries have no separate schema; they are nested in the incident.
- **[Derived]** As nested models, they appear under `$defs` in `incident.schema.json` (G6).
- Whether separate gap records are written in a later phase remains unresolved under ADR-0011, open question 2, and is not decided here.

### G7. Sync test

1. **[User]** The test regenerates each schema in memory and compares its bytes with the file in `docs/schemas/`.
2. **[User]** Every file in `docs/schemas/`, including any in subdirectories, must be one the generator produces. The set of files in `docs/schemas/` must equal the generator's output set exactly. A model with no generated file fails, and so does any other file in `docs/schemas/`.
3. **[User]** The test is read-only. It never writes or regenerates files.
4. **[User]** A failure message names the regeneration command (G3).
5. **[User]** The serialization-mode test of G2 runs alongside it.

### V. Strict validation (open question 1)

- **[User]** Every record model validates strictly: input must already have the field's type. Pydantic's default (lax) conversion is not used. This applies to every record model, including its nested models.
- **[User]** [ADR-0016] C1 (unknown fields), K1 (key presence) and the open objects (`raw`, `values`, `tool_versions`) are unchanged.
- **[User]** Record files stored as JSON or JSON Lines are validated from their JSON text (Pydantic's JSON mode), one line at a time for JSON Lines files ([ADR-0012]). Strict validation of Python objects rejected the ISO 8601 timestamp string tested (probe), so such a file is not decoded into Python objects before validation.
- **[Derived]** Records built in memory are validated in Python-object mode, where a timestamp must already be a `datetime` object. The checks of [ADR-0016] T1 on its time zone and offset apply unchanged. Whether and how records read from Parquet (§12, §30) are validated is a Phase 2 store decision and is not decided here.

**Timestamps in JSON input:**

- **[ADR-0016] T1, unchanged:** "Timezone-aware UTC only. The offset must be zero, written as `Z` or `+00:00`." Naive timestamps and timestamps with a non-zero offset are rejected. Models do not convert.
- **[Derived] Reading of T1:** "written as `Z` or `+00:00`", together with §11.1's "UTC, ISO 8601", is read as requiring a timestamp in JSON input to be an ISO 8601 date-time string that ends in `Z` or `+00:00`.
  - The shared timestamp type checks the input text before the text is parsed.
  - It therefore rejects a numeric string such as `"1728122531"`, which strict JSON validation alone accepts (probe).
- **[Derived]** This applies T1's existing wording. ADR-0016 is not amended, and no accepted input form is added. If this reading is not accepted, T1 itself must be amended instead (Alternatives).
- The accepted timestamp forms are set out below (open question 6, resolved 2026-10-14).

**Accepted timestamp forms (open question 6, amendment of 2026-10-14):**

- **[User]** In JSON input, a timestamp is accepted only as a string of this form, checked against the whole string:
  - `YYYY-MM-DDTHH:MM:SS`, then a `.` and exactly three or exactly six fraction digits, then `Z` or `+00:00`;
  - the digits are ASCII `0` to `9`, and the `T` and the `Z` are uppercase.
- **[User]** Every other form is rejected. Examples: no fraction digits; one, two, four or five fraction digits, or seven or more; a space or a lowercase `t` between date and time; a lowercase `z`; omitted seconds; a date alone; surrounding whitespace; digits other than ASCII `0` to `9`; ISO 8601 basic format (`20261005T100211.450Z`); a comma before the fraction.
- **[ADR-0016] T1:** the offset is written as `Z` or `+00:00`, so other zero-offset spellings such as `-00:00`, `+0000` and `+00` are rejected, as are non-zero offsets and timestamps with no offset.
- **[Derived]** The form as a regular expression: `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.([0-9]{3}|[0-9]{6})(Z|\+00:00)$`. `[0-9]` is used instead of `\d`, which in Python also matches non-ASCII digits. Python code matches it with `re.fullmatch`, because `$` alone also matches before a final newline.
- **[Derived]** This is the form [ADR-0016] T1 writes ("Millisecond digits", "Microsecond digits only when the value is more precise than a millisecond", ending in `Z`), plus the `+00:00` that T1 accepts on input. Every typed timestamp in the blueprint's examples has this form (§18, §22, §31). No other form is added.
- **[User]** Six fraction digits whose last three are zero are accepted, and the value is written back with three digits, as T1's output rule requires: `.450000Z` is written as `.450Z`. A value with a non-zero microsecond part keeps six digits.
- **[User]** A string of the accepted form that is not a valid date and time is rejected, for example month 13, 30 February, hour 24, minute 60 or second 60. It is never normalised or rolled over into another value; for example, hour 24 is not read as midnight of the next day ([ADR-0016] T1, "Models do not convert"; §37). A probe of 2026-10-14 found each of these examples rejected, both by Pydantic's own parsing and by `datetime.fromisoformat`; tests cover them.
- **[User]** In Python-object mode, a `datetime` is accepted when it is timezone-aware and its UTC offset is zero, whatever its time-zone object; `datetime.timezone.utc` is not required. A naive `datetime` or a non-zero offset is rejected ([ADR-0016] T1).
- **[User]** The timestamp type's JSON Schema states both `"format": "date-time"` and the regular expression above as `"pattern"`, identically in validation and serialization mode (G2).
- **[Derived]** The type declares this JSON Schema itself, as part of the model definition. This is not post-processing of Pydantic's output (G4).
- **[User] Build approach (decided 2026-10-14):** in JSON input, the type parses the checked text with `datetime.fromisoformat`. Its own output format applies to JSON output only; Python-object output keeps the `datetime`. Writing a timestamp that is not timezone-aware with a zero UTC offset is refused.
- **Not decided here:** how source values more precise than a microsecond are reduced ([ADR-0016] open question 1); whether timestamps other than `ts_utc` need their own original value and precision label, and how coarse source values are written ([ADR-0009] open questions 7 and 8). Source text in any other form is kept in `ts_original`, which is a plain string ([ADR-0016] T1).

**Reading record files (amendment of 2026-10-14):**

- **[User]** JSON and JSON Lines record files are read through one shared function, `validate_json_record(model, text)`, which returns the validated record. Each JSON Lines record is passed to it separately.
- **[User]** The function rejects any JSON object that repeats a key, at any depth: at the top level, inside a nested object, inside an open object, or when a whole open object is repeated. The same key in different objects is allowed. It checks duplicate keys only; all other checks are made by the model, including the rules on open-object values ([ADR-0016] section 2).
- **Basis:** [Blueprint] §37, "rather than continuing with partial or altered data", and [ADR-0016] C1, "Unknown fields are never silently discarded". The blueprint does not mention duplicate keys; this is a project decision. A read-only probe of the locked Pydantic (2.14.0, 2026-10-14) found that its JSON parsing keeps the last of repeated keys, silently, at every level.
- **[Derived]** Validating JSON text with Pydantic directly skips the duplicate-key check, so every reader of record files, and every test that reads fixtures, uses the function.

**Rules the published schemas cannot express (amendment of 2026-10-14):**

- **[User]** The generated schemas describe each record's structure and types. These rules are enforced only by the models and by `validate_json_record`:
  - R1, the process key rule: `process.guid` may be null only if `process.pid` and `process.start` are both set ([ADR-0009] section 3.4);
  - R2, calendar validity of timestamps, which the schema states only through `format: date-time` (see Consequences);
  - R3, the rules on open-object values ([ADR-0016] section 2). NaN and Infinity are not valid JSON, but a number such as `1e400` is, and the schema allows it;
  - R4, no duplicate keys (above). JSON Schema checks parsed data, in which repeated keys no longer appear;
  - R5, strict integers. In JSON Schema draft 2020-12, `"type": "integer"` also matches a number with a zero fractional part, such as `10.0`, which the strict models reject.
- **[User]** No schema rules are written by hand and no JSON Schema validator library is added. Where a rule belongs to one record model, that model's docstring states it in one sentence, so it appears in the generated schema's `description`. For the normalised event: the process key rule on the process object, and the reading and open-object rules on the event itself.

## Alternatives considered

| Alternative | Outcome |
|---|---|
| G1: `<record>.json` | Rejected: schema files are hard to tell apart from data files and fixtures. |
| G1: version in the file name (`event-1.0.schema.json`, or a directory per version) | Deferred: only one version of each schema exists, and keeping old files would need old models (§40, "add abstraction only on the second use"). |
| G1: `normalised-event.schema.json` | Rejected: §30 says "event". |
| G1: one schema for the whole ground-truth file | Rejected: a JSON Schema describes one JSON document, while the file holds two kinds of record ([ADR-0012]). |
| G2: validation mode only, with no check | Rejected: what TraceHound writes could drift from the published schema without notice. |
| G2: serialization mode only | Rejected: not what readers validate against, and the same drift is possible. |
| G2: both modes as separate files | Rejected: twice the files, and every difference would need explaining. |
| G3: a script in a new `scripts/` directory | Rejected: not in the §30 layout. |
| G3: a CLI subcommand now | Deferred: the CLI and any framework it needs are not decided, and a framework would be a new dependency (§40). |
| G3: regeneration through a pytest option | Rejected: a test that writes files mixes testing with tooling. |
| G4: sorting all keys, including properties | Rejected: properties would lose the field order the ADRs use. |
| G4: `ensure_ascii=True` | Rejected: escapes characters such as `§` in descriptions. |
| G5: no `$schema` | Rejected: a reader could not tell which draft a file uses. |
| G5: `$schema` and `$id` | Rejected for now: no stable public URL exists, and an invented `$id` would be misleading. |
| G6: separate files for nested models, joined by `$ref` | Rejected: needs reference handling and a resolver, and no nested model is shared between records yet (§40). |
| G6: one combined file | Rejected: departs from §30's separate schemas and hides each schema's own version. |
| G7: checking only files named `*.schema.json` | Rejected: D4 covers every file in `docs/schemas/`, so another file there would escape the check. |
| G7: comparing parsed JSON | Rejected: a file reformatted by hand would pass, weakening D4's "never edited by hand". |
| V: lax validation (Pydantic's default) | Rejected: it silently converts wrong-type input, for example numbers and numeric strings to timestamps and `"yes"` to `true` (probe). |
| V: strict validation for selected types only | Rejected: each new field needs its own judgement, and a missed field is silently lax. |
| V: strict validation requested at each validation call | Rejected: one call without it silently reverts to lax. |
| V: strict validation alone for timestamps | Rejected: strict JSON validation accepts numeric strings as timestamps (probe). |
| V: amending [ADR-0016] T1 to state the text-form rule | Not adopted: T1's wording already says how the offset is written, and section V applies that reading. It remains the route if the reading is not accepted. |
| Open question 6: any RFC 3339 date-time with a zero offset | Rejected: admits forms TraceHound never writes, such as a lowercase `t` or `z`, a space separator and any number of fraction digits. |
| Open question 6: no fraction digits, or one to six | Rejected: a value written without fraction digits does not show millisecond precision (§11.1, [ADR-0009] section 3.3a); the other lengths are forms T1 never writes. |
| Open question 6: more than six fraction digits, truncated or rounded | Rejected: alters the value (§37). A Python `datetime` holds at most microseconds; handling finer source values is [ADR-0016] open question 1. |
| Open question 6: six digits ending in `000` rejected as non-canonical | Rejected: the value is a valid UTC timestamp and is unchanged when written with three digits. |
| Open question 6: invalid date or time values normalised or rolled over (for example hour 24 read as the next day) | Rejected: alters the value (§37; [ADR-0016] T1, "Models do not convert"). |
| Open question 6: the text check in the model only, with no `pattern` in the published schema | Rejected: the published schema would accept strings the model rejects (D4). |
| Open question 6: in Python-object mode, only `datetime.timezone.utc` | Rejected: T1 requires a zero offset, not a particular time-zone object. |
| V: duplicate keys accepted, keeping the last value (Pydantic's behaviour) | Rejected: earlier values are dropped without notice (§37; [ADR-0016] C1; probe). |
| V: the duplicate-key decision deferred to the first stage that reads record files | Rejected: Phase 0 fixtures would be read without the check. |
| V: the reader also rejects non-finite numbers | Rejected: [ADR-0016] section 2 rejects them in the model, and each rule is enforced in one place. |
| V: rules the schemas cannot express written into the schema by hand, or checked with a JSON Schema validator | Rejected: a hand-written schema contradicts D4 and G4, and could not be tested without a validator library, a new dependency (§40). Most of R2 to R5 cannot be expressed in JSON Schema at all. |

## Consequences

- `docs/schemas/` holds exactly seven files in Phase 0, one per record model in the G1 table, and no other files.
- Any documentation about the schemas lives outside `docs/schemas/`.
- No JSON Schema validator library is needed. Fixtures are validated through the Pydantic models ([ADR-0016] section 4, [Matrix] 13).
- Model docstrings and Pydantic's field titles appear in the generated files. Editing them changes a schema file, and the sync test fails until it is regenerated.
- The shared timestamp type of [ADR-0016] T1 must give the same JSON Schema in both modes, or the G2 test fails.
- A Pydantic upgrade that changes the output fails the sync test until the files are regenerated and reviewed ([ADR-0017]).
- The generator ships inside the package. It is part of the same code that the tests run (§30).
- Wrong-type input in a record file is rejected, not converted: for example `"10"` for `event.code` or `"yes"` for `expected_detection`.
- Invalid fixtures cover each wrong-type case of the probe, including the numeric-string timestamp. All must fail validation.
- A loader that decodes a JSON or JSON Lines file into Python objects before validation would reject every timestamp. Such files are validated from their JSON text (section V).
- The Phase 2 normaliser converts source values to the field types explicitly before it builds a record. Records that fail mapping are counted and listed in a parse-coverage report (§12).
- Scenario files in YAML must reach the models as JSON text. The YAML library is not decided here ([ADR-0013] open question 5).
- The millisecond form of the T1 output (for example `…11.450Z`) was accepted by strict JSON validation (probe). A microsecond value (`…11.450123+00:00`) was read successfully in a later probe (2026-10-14), and tests confirm that every accepted form, once written, validates again to the same value.
- A typed timestamp without fraction digits, such as `"2026-10-05T10:01:58Z"`, is rejected. In the blueprint this form appears only in the §31 evidence example, inside the open object `values`, which [ADR-0016] T1 does not cover.
- Hand-written fixtures write typed timestamps in the accepted form, as the §22 and §31 examples do.
- Writing a timestamp and validating the written text again preserves the timestamp value and its precision: no non-zero digit is lost and none is added. It does not preserve the digit count of the original input: six-digit input whose last three digits are zero is written back with three digits. The precision label `ts_precision` is a separate field ([ADR-0009] section 3.3a), unaffected by the timestamp type.
- The published `pattern` checks the text form only. A JSON Schema validator that does not assert `format` accepts a string such as `"2026-02-30T10:00:00.000Z"`, which the model rejects. Fixtures are validated through the models ([ADR-0016] section 4).
- Every stage that reads JSON or JSON Lines record files uses `validate_json_record`. Reading such files with Pydantic's JSON validation alone would skip the duplicate-key check.
- Each record's text is parsed twice: once to find repeated keys, and once by Pydantic.
- A record that passes a generic JSON Schema validator can still be rejected by the models (R1 to R5, section V).

## Open questions

1. **Strict or lax validation (resolved 2026-10-11, section V):** every record model validates strictly, and record files stored as JSON or JSON Lines are validated from their JSON text. The read-only probe of the locked Pydantic is recorded in Context. Strict JSON validation accepts numeric strings as timestamps, so the shared timestamp type also checks the text form, as a [Derived] reading of [ADR-0016] T1. Relevant: §11.1, §37 ("rather than continuing with partial or altered data"), [ADR-0016] T1 and C1.
2. **Generator module name (resolved 2026-10-14, G3):** `tracehound.models.generate_schemas`, regenerated with `uv run --locked python -m tracehound.models.generate_schemas`.
3. **Names when several versions are supported (G1):** how files are named once more than one version of a schema is accepted at the same time. Decided when a second supported version is needed.
4. **CLI subcommand or Makefile target (G3):** whether regeneration is also offered through `cli.py` or the §30 `Makefile`. Decided when those exist.
5. **`$id` (G5):** decided when a stable public URL exists. The repository stays private during development (D2), and §32 says "Publish the repository after phase 7".
6. **Accepted timestamp text forms (resolved 2026-10-14, section V):** in JSON input, an uppercase `T`, exactly three or six fraction digits, and `Z` or `+00:00`; every other form is rejected, and invalid date or time values are rejected, never rolled over. In Python-object mode, any timezone-aware `datetime` with a zero UTC offset. The published schema states `format` and `pattern`. [ADR-0016] open question 1 and [ADR-0009] open questions 7 and 8 stay open.

## Amendments

- **2026-10-14, open question 6:** section V adds the accepted timestamp forms, in JSON input and in Python-object mode, the rejection of invalid date and time values, and the timestamp type's published `format` and `pattern`. Open question 6 is resolved. Alternatives gain seven rows and Consequences four bullets. The label definitions note the new decision dates. No earlier decision changes; [ADR-0016] is not amended.
- **2026-10-14, reading record files and schema limits:** section V adds that JSON and JSON Lines record files are read through `validate_json_record`, which rejects duplicate keys, and lists the rules the generated schemas cannot express. Alternatives gain four rows and Consequences three bullets. The label definitions note the decision. No earlier decision changes, and open questions are unchanged.
- **2026-10-15, implementation alignment:** after the first model and the generator passed their tests, section V's wording now matches the build: the timestamp text is checked before it is parsed, the 2026-10-14 probe rejected the invalid date and time examples, and a bullet records the build approach decided on 2026-10-14 (parsing with `datetime.fromisoformat`, JSON-only output format, writing refuses a timestamp that is not UTC). G3 and open question 2 record the generator module and its command. The Consequences note on microsecond output now says tests confirm it. No decision changes.
