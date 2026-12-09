# ADR-0006: Build backend and uv pinning

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §30, §37, §41
- **Transcribes:** decision D6 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §30:** the package lives in `src/tracehound/`, and the same code runs from the command line, the API and the tests.
- **[Blueprint] §37, §41:** pinned versions with hashes in a lock file; uv with a hashed lock file is the recommended dependency tool.

## Decision

- **[User] D6:**
  - The build backend is `uv_build==0.12.23`. It is a build-time requirement only, never a runtime dependency. It makes the `src/tracehound/` package (§30) installable and importable by tests, the CLI and the API.
  - `[tool.uv] required-version = "==0.12.23"` pins uv itself.
  - The blueprint's "hashed lock file" (§37, §41) is taken to cover build dependencies too. `uv.lock` does not record `[build-system]` requirements, so `uv_build` is pinned and hash-verified through `[tool.uv] build-constraint-dependencies`. uv records those hashes in `uv.lock`.
  - Hashes come from PyPI and cover only the `win_amd64` wheel (development) and the `manylinux_2_17_x86_64` wheel (CI). Any other platform fails hash verification until its hash is added.
  - Upgrading uv is deliberate: update `required-version`, the `uv_build` pin and its hashes together, then re-lock.

## Alternatives considered

Not recorded when D6 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- `pyproject.toml` carries the pins and hashes, and `uv.lock` records them.

## Open questions

None recorded.
