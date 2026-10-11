# ADR-0018: JSON Schema generation

- **Status:** Proposed
- **Date:** 2026-10-11
- **Blueprint sections:** §12, §30, §32, §37, §40, §43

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

## Decision

Labels used in this ADR:
- **[Blueprint]**: stated in the blueprint.
- **[D4], [D5], [D7]**: decisions in CLAUDE.md.
- **[ADR-nnnn]**: set by that accepted ADR.
- **[Matrix]**: approved in the Phase 0 decision matrix, as recorded in an accepted ADR. This is not blueprint text.
- **[User]**: the user's decision of 2026-10-11 on questions G1 to G7. These are proposed project decisions, not blueprint requirements. They take effect when this ADR is accepted.
- **[Derived]**: inferred by this ADR from the sources above. It is not stated explicitly in the blueprint, in an accepted ADR or in the user's decisions. It takes effect when this ADR is accepted.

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
- **[User]** The module's exact name is decided when the first model is implemented (open question 2).
- **[Derived]** The regeneration command is `uv run --locked python -m <module>`, from running the G3 module through uv with `--locked` ([D7]). No accepted source states this exact command. It is fixed together with the module name.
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

## Consequences

- `docs/schemas/` holds exactly seven files in Phase 0, one per record model in the G1 table, and no other files.
- Any documentation about the schemas lives outside `docs/schemas/`.
- No JSON Schema validator library is needed. Fixtures are validated through the Pydantic models ([ADR-0016] section 4, [Matrix] 13).
- Model docstrings and Pydantic's field titles appear in the generated files. Editing them changes a schema file, and the sync test fails until it is regenerated.
- The shared timestamp type of [ADR-0016] T1 must give the same JSON Schema in both modes, or the G2 test fails.
- A Pydantic upgrade that changes the output fails the sync test until the files are regenerated and reviewed ([ADR-0017]).
- The generator ships inside the package. It is part of the same code that the tests run (§30).

## Open questions

1. **Strict or lax validation (must be decided, with the user's approval, before the event model is written):** no accepted ADR decides whether models convert input of the wrong type. It is not decided here.
   - In its default (lax) mode, Pydantic may accept the string `"10"` for an integer field such as `event.code` and convert it to `10`.
   - In the same mode, Pydantic may accept a number for a datetime field and read it as a Unix time. This behaviour has not been verified for the locked version. It is to be confirmed by a read-only check when this question is considered.
   - Whether [ADR-0016] T1's wording ("The offset must be zero, written as `Z` or `+00:00`") already excludes such input is part of this question.
   - Relevant: §37 ("rather than continuing with partial or altered data"), [ADR-0016] T1 and C1.
2. **Generator module name (G3):** decided when the first model is implemented. The regeneration command is fixed with it.
3. **Names when several versions are supported (G1):** how files are named once more than one version of a schema is accepted at the same time. Decided when a second supported version is needed.
4. **CLI subcommand or Makefile target (G3):** whether regeneration is also offered through `cli.py` or the §30 `Makefile`. Decided when those exist.
5. **`$id` (G5):** decided when a stable public URL exists. The repository stays private during development (D2), and §32 says "Publish the repository after phase 7".
