# ADR-0002: Git setup

- **Status:** Accepted
- **Date:** 2026-10-05
- **Blueprint sections:** §32
- **Transcribes:** decision D2 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §32:** "Publish the repository after phase 7".
- The blueprint does not specify the branch name, the content of the first commit or where the repository is hosted during development.

## Decision

- **[User] D2:**
  - The default branch is `main`.
  - The initial commit contains only the blueprint DOCX and `CLAUDE.md`.
  - No GitHub remote is configured yet. None is added, and nothing is pushed anywhere, without explicit approval.
  - The repository stays private during development. Public release is decided after Phase 7 (§32).

## Alternatives considered

Not recorded when D2 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- Any remote, and any push, needs the user's explicit approval.

## Open questions

None recorded.
