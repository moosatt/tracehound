# ADR-0001: Python version for the development environment

- **Status:** Accepted
- **Date:** 2026-10-05
- **Blueprint sections:** §8, §41
- **Transcribes:** decision D1 in `CLAUDE.md` ("Approved decisions"), written before `docs/adr/` existed.

## Context

- **[Blueprint] §8, §41:** the language is Python 3.11 or later; pySigma 2 requires Python 3.11 or later.
- The blueprint does not name an exact interpreter release for development.

## Decision

- **[User] D1:** the development environment uses Python 3.11.9, 64-bit.
- It meets the blueprint's Python 3.11+ requirement, and it is the last 3.11 release with a Windows installer.
- The user installs and verifies it. Claude must not install Python.

## Alternatives considered

Not recorded when D1 was made. This ADR transcribes the decision as it stands in `CLAUDE.md` and adds none.

## Consequences

- `.python-version` pins the interpreter to 3.11.9.

## Open questions

None recorded.
