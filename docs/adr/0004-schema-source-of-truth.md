# ADR-0004: Schema source of truth

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §30, §32
- **Transcribes:** decision D4 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §30:** `docs/schemas/` holds the record schemas, and `src/tracehound/models/` holds the Pydantic schemas.
- **[Blueprint] §32:** Phase 0 delivers "Schemas in `docs/schemas/`", and it is done when "Fixtures validate against every schema".
- The blueprint does not say which of the two is the source of truth.

## Decision

- **[User] D4:**
  - Pydantic models are the source of truth for schemas.
  - The files in `docs/schemas/` are JSON Schema generated from the Pydantic models and are never edited by hand. A test fails if a generated file differs from the models.

## Alternatives considered

Not recorded when D4 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- How the files are generated and checked is decided in ADR-0018.

## Open questions

None recorded.
