# ADR-0005: Phase 0 schema scope

- **Status:** Accepted
- **Date:** 2026-10-06
- **Blueprint sections:** §30, §31, §32
- **Transcribes:** decision D5 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §32:** Phase 0 covers the "event schema, finding and incident schemas, ground-truth format".
- **[Blueprint] §30:** `docs/schemas/` holds "event, finding, evidence, incident, ground-truth schemas".
- **[Blueprint] §31:** defines further objects, such as links, sequences, timeline events and evaluation results.

## Decision

- **[User] D5:**
  - Phase 0 schemas cover event, finding, evidence, incident, ground-truth and scenario records.
  - Link, sequence, timeline and evaluation-result schemas are deferred to their later phases.

## Alternatives considered

Not recorded when D5 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- ADR-0018 G1 lists the Phase 0 schema files, with ground truth split into header and step records (ADR-0012).

## Open questions

None recorded.
