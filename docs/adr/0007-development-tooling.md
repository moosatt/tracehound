# ADR-0007: Development tooling

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §36, §37, §41
- **Transcribes:** decision D7 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §36, §41:** pytest, Hypothesis, Ruff, mypy and pre-commit; a pre-commit run applies formatting, linting and type checks.
- **[Blueprint] §37:** safe YAML loading, no unpickling of untrusted data, and values passed as query parameters, never concatenated.

## Decision

- **[User] D7:**
  - The tools are those the blueprint requires (§36, §41): pytest 9.1.1, Hypothesis 6.168.5, Ruff 0.16.10, mypy 2.4.0 and pre-commit 4.6.2. They sit in the uv `dev` dependency group and are never runtime dependencies.
  - `pyproject.toml` holds lower bounds. The exact versions and SHA-256 hashes of every artefact are fixed in `uv.lock`. Every command uses `--locked`, so a stale lock fails instead of re-resolving. Upgrades are deliberate re-locks.
  - pre-commit uses `repo: local` hooks that run `uv run --locked` (`ruff format`, `ruff check`, `mypy`). No separately downloaded hook repositories are used, so the tools stay under the lock's hashes and mypy sees the project's dependencies.
  - pytest runs with `--import-mode=importlib`, `--strict-markers` and `--strict-config`. The Ruff lint rules are `E`, `F`, `W`, `I`, `B`, `UP` and `S`. The `S` rules enforce §37 (unsafe YAML loading, pickle, SQL built from strings), and `S101` is allowed in tests only. mypy runs in strict mode over `src` and `tests`.
  - Deferred: the Hypothesis fixed-seed profile (§36) comes with the first property-based test, and the Pydantic mypy plugin comes with Pydantic.
  - PyYAML is present only as a pre-commit dependency in the dev group. It does not decide the runtime YAML library, which still needs an ADR.

## Alternatives considered

Not recorded when D7 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- The Pydantic mypy plugin was later enabled by ADR-0017, step 4.4.

## Open questions

- The Hypothesis fixed-seed profile, with the first property-based test.
- The runtime YAML library (a separate ADR).
