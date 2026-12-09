# Architecture decision records

Decisions that shape the design are written as short architecture decision records (blueprint §30). The authoritative specification is `docs/TraceHound Complete Technical Blueprint.docx`; an ADR records a decision the blueprint leaves open, or how a conflict in it is handled. An ADR never overrides the blueprint.

## Numbering

- ADR numbers 0001–0007 match decisions D1–D7 in `CLAUDE.md` ("Approved decisions"). ADRs from 0008 onward have no matching numbered decision in `CLAUDE.md`.
- 0001–0007 transcribe decisions D1–D7, which were approved before this directory existed. They add nothing to those decisions.
- New decisions continue from 0008.

## Status values

- **Proposed**: drafted, awaiting the user's approval.
- **Accepted**: approved by the user.
- **Superseded by ADR-NNNN**: replaced by a later decision.

## Template

Each ADR has these sections:

1. **Context**: what the blueprint requires (cited by section) and what it leaves open or contradicts.
2. **Decision**: what we decided. Blueprint requirements and our own decisions are labelled separately.
3. **Alternatives considered**: each with the reason it was rejected.
4. **Consequences**: what follows from the decision.
5. **Open questions**: ambiguities this ADR deliberately does not resolve.

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-python-version.md) | Python version for the development environment | Accepted |
| [0002](0002-git-setup.md) | Git setup | Accepted |
| [0003](0003-blueprint-documentation.md) | Blueprint documentation | Accepted |
| [0004](0004-schema-source-of-truth.md) | Schema source of truth | Accepted |
| [0005](0005-phase-0-schema-scope.md) | Phase 0 schema scope | Accepted |
| [0006](0006-build-backend-and-uv-pinning.md) | Build backend and uv pinning | Accepted |
| [0007](0007-development-tooling.md) | Development tooling | Accepted |
| [0008](0008-severity-values.md) | Severity values | Accepted |
| [0009](0009-normalised-event-layout.md) | Normalised event layout | Accepted |
| [0010](0010-evidence-record.md) | Evidence record | Accepted |
| [0011](0011-gap-representation.md) | Gap representation | Accepted |
| [0012](0012-ground-truth-file-format.md) | Ground-truth file format | Accepted |
| [0013](0013-scenario-step-details.md) | Scenario step details | Accepted |
| [0014](0014-finding-record.md) | Finding record | Accepted |
| [0015](0015-incident-record.md) | Incident record | Accepted |
| [0016](0016-model-conventions.md) | Model conventions | Accepted |
| [0017](0017-pydantic-dependency.md) | Pydantic as a runtime dependency | Accepted |
| [0018](0018-json-schema-generation.md) | JSON Schema generation | Accepted |
