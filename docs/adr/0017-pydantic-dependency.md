# ADR-0017: Pydantic as a runtime dependency

- **Status:** Accepted
- **Date:** 2026-10-10
- **Blueprint sections:** §12, §30, §36, §37, §40, §41

## Context

### What the blueprint requires

- **Stack (§41):** layer "Schemas and config", technology "Pydantic models; YAML configuration loaded safely and hashed". Purpose "Typed records and reproducible runs". Tier **Required**. Reason "Validation and provenance".
- **Backend (§30):** "Typed with Pydantic models; pure functions where possible; no global state". The repository layout has `models/` for "Pydantic schemas".
- **New dependencies (§40):** "every new dependency needs an architecture decision record".
- **Supply chain (§37):** "Pinned versions with hashes in a lock file, dependency auditing in CI".
- **Pinning (§36, §30):** "pinned dependency versions"; "Every external tool version is pinned."

### Decisions this depends on

- **D4 (CLAUDE.md):** Pydantic models are the source of truth for schemas. The JSON Schema files in `docs/schemas/` are generated from them and checked by a test.
- **D6 and D7 (CLAUDE.md):** uv with `uv.lock`; every artefact hash-verified; every command run with `--locked`; upgrades are deliberate re-locks. D7 defers the Pydantic mypy plugin until Pydantic is added.
- **ADR-0009 to ADR-0016:** define the Phase 0 records that the models implement. ADR-0016 requires models that reject unknown fields (C1), accept only UTC timestamps and write them in a fixed format (T1), and generate JSON Schema (D4).

### Current state

- `pyproject.toml` has no runtime dependencies (`dependencies = []`). Pydantic would be the first.

## Decision

Labels used in this section:
- **[Blueprint]**: stated in the blueprint.
- **[D4], [D6], [D7]**: decisions in CLAUDE.md.
- **[User]**: the user's explicit decision.
- **[Proposed]**: proposed while drafting this ADR; approved when this ADR was accepted.

1. **[Blueprint] §41, §30** Pydantic is the library for TraceHound's typed records (models in `src/tracehound/models/`).
2. **[Proposed]** It is a **runtime** dependency in `[project] dependencies`, because the pipeline stages validate records at run time (§12, a stage refuses unknown schema versions). It is not a development-only tool.
3. **[Proposed]** The version is not chosen in this ADR. §41 says: "Pin whatever is current when the project starts and re-verify then." CLAUDE.md §8 words this as "Pin whatever is current when each is adopted, and re-verify then." **[User] 2026-10-11:** Pydantic takes the stable release current when it is added, as a project interpretation of §41 (open question 1).
   - `pyproject.toml` holds a lower bound, as for the D7 tools. The exact version and the SHA-256 hash of every artefact, including Pydantic's own dependencies, are fixed in `uv.lock` [D6, D7].
4. **[Proposed]** Adoption steps, each needing the user's approval:
   1. `uv add` for Pydantic at the version decided under open question 1, with `--no-sync`, which updates `pyproject.toml` and `uv.lock` only.
   2. Review the lock change: the Pydantic version, every package it pulls in, and wheels for both platforms in use (Windows x86-64 for development, Linux x86-64 for CI).
   3. `uv sync --locked`.
   4. Enable the Pydantic mypy plugin, deferred by D7, in a separate approved change.
5. **[Proposed]** Scope: typed records and their JSON Schemas only. YAML loading (§41, "YAML configuration loaded safely") is a separate decision (ADR-0013, open question 5) and is not covered here. Whether the configuration itself (§30, "One versioned YAML configuration, hashed into every run") is validated with Pydantic models is not decided here either (open question 3).

## Alternatives considered

The blueprint names no alternative to Pydantic. The alternatives below are our assessment.

| Alternative | Outcome |
|---|---|
| Standard-library `dataclasses` plus a separate JSON Schema validator | Rejected: still a new dependency, and the JSON Schema would become the hand-written source, contrary to D4. |
| Hand-written validation code | Rejected: more code to test, and no generated JSON Schema for D4. |
| Another modelling library (for example attrs with cattrs, msgspec or marshmallow) | Rejected: not in the blueprint's stack (§41); it would need its own ADR and would depart from §30 and §41. |
| Pydantic as a development-only dependency | Rejected: records are validated at run time by the pipeline stages (§12), not only in tests. |

## Consequences

- The package gets its first runtime dependency. Installing TraceHound installs Pydantic and the packages it depends on.
- Those packages enter the supply chain covered by §37. They are pinned and hash-verified through `uv.lock`, and dependency auditing in CI (§37) covers them once CI exists.
- If Pydantic or a package it depends on ships compiled wheels, `uv.lock` must contain wheels for both platforms in use, or installation fails.
- The Phase 0 models can implement ADR-0016: rejecting unknown fields (C1), the shared UTC timestamp type with its own output format (T1), and JSON Schema generation for `docs/schemas/` (D4).
- Upgrading Pydantic is a deliberate re-lock (D7). An upgrade that changes the generated JSON Schema makes the D4 test fail until the schemas are regenerated and reviewed.

## Open questions

1. **Version (updated 2026-10-11; rule decided, exact version recorded in Amendments):** the exact version is decided before step 4.1, so that `uv add` does not choose it by default. It is checked again at step 4.2, then recorded in an amendment to this ADR. The sources differ on the rule for choosing it:
   - §41: "Pin whatever is current when the project starts and re-verify then." The blueprint does not say when the project starts. Its list of current versions is dated 5 October 2026.
   - CLAUDE.md §8: "Pin whatever is current when each is adopted, and re-verify then." CLAUDE.md §0 says the blueprint wins where the two disagree.

   Candidates:
   - (a) The stable release current at the project start date, as §41 says. This needs a project start date, which the blueprint does not give. Because a newer stable release now exists (see the PyPI check below), it also needs an exact version pin or a resolution cut-off date, and a matching amendment to Decision 3, whose sub-bullet puts a lower bound in `pyproject.toml`.
   - (b) The stable release current when Pydantic is added. This follows the wording of CLAUDE.md §8, but would be recorded as a project interpretation of §41, not as a blueprint requirement.

   **[User] Decision (2026-10-11): (b).** Pydantic takes the stable release current when it is added (step 4.1). This is a project interpretation of §41 for a dependency adopted after the project started. It is not the blueprint's literal wording, which is candidate (a). The decision covers Pydantic only.

   PyPI check (2026-10-11; source: https://pypi.org/pypi/pydantic/json; first upload times, UTC):
   - 2.13.5, first uploaded on 2026-08-28, was the stable release current on 5 October 2026. The pre-release 2.14.0b2 (2026-09-09) was newer, but is not a stable release.
   - 2.14.0 was first uploaded on 2026-10-08. It is the latest stable release in the checked metadata.
   - Under (a), the version depends on the start date chosen: 2.13.5 for 5 October 2026. Under (b), it would be 2.14.0 if Pydantic were added now. Pydantic's own dependencies were not checked.
2. **Index (resolved on acceptance):** this ADR is listed in `docs/adr/README.md`.
3. **Configuration models:** §41's "Schemas and config" row lists "Pydantic models; YAML configuration loaded safely and hashed", but does not say whether the configuration is validated with Pydantic models. Not decided in this ADR; decided with the configuration loader (`config.py`, §30).

## Amendments

- **2026-10-11, version adopted (steps 4.1 to 4.3):** under decision (b), Pydantic 2.14.0, the stable release current when it was added (PyPI check of 2026-10-11, https://pypi.org/pypi/pydantic/json). `pyproject.toml` holds `pydantic>=2.14.0`. `uv.lock` fixes `pydantic` 2.14.0 and `pydantic-core` 2.50.0, the exact version Pydantic 2.14.0 requires, together with `annotated-types` 0.8.0 and `typing-inspection` 0.4.4. `typing-extensions` 4.16.0 was already locked. Every locked artefact has a SHA-256 hash, and `pydantic-core` has CPython 3.11 wheels for Windows x86-64 and Linux x86-64. `uv sync --locked` and the checks passed. Step 4.4, the Pydantic mypy plugin, is not done yet. No decision changes.
- **2026-10-11, mypy plugin enabled (step 4.4):** `[tool.mypy]` in `pyproject.toml` adds `plugins = ["pydantic.mypy"]`. No `[tool.pydantic-mypy]` section is added, so the plugin's optional settings keep their defaults. The plugin ships with the locked Pydantic 2.14.0, so no new dependency was required and `uv.lock` is unchanged. No decision changes.
