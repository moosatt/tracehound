# ADR-0003: Blueprint documentation

- **Status:** Accepted
- **Date:** 2026-10-05
- **Blueprint sections:** all (the blueprint is the specification)
- **Transcribes:** decision D3 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- The authoritative specification is `docs/TraceHound Complete Technical Blueprint.docx`. A readable working copy is needed for everyday reference.

## Decision

- **[User] D3:**
  - `docs/blueprint.md` is the derived, readable working copy of the blueprint.
  - `docs/TraceHound Complete Technical Blueprint.docx` remains the authoritative source. The DOCX must not be modified.
  - The derived copy never replaces or overrides the DOCX, and it is not edited to change the specification.

## Alternatives considered

Not recorded when D3 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- `docs/blueprint.md` records in its header the SHA-256 of the DOCX it was extracted from. When source verification is needed, the DOCX is checked, and the DOCX wins.

## Open questions

None recorded.
