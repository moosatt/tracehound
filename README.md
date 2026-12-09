# TraceHound

An evidence-first investigation and evaluation engine for Windows and Active Directory attacks. It is designed to reconstruct an attack from telemetry and forensic artefacts, link related findings into one incident, and measure its own accuracy against recorded ground truth.

**Status: early stage (Phase 0, design and data models).** There is no detection or hunting code yet. What exists is the specification, the architecture decisions and the validated data model the engine will be built on.

## Central idea

Every conclusion about an attack must be traceable to evidence, and every claim about detection quality must be measured against what really happened in a lab.

## What is in this repository

**Technical blueprint** (docs/TraceHound Complete Technical Blueprint.docx, with a Markdown copy in docs/blueprint.md): the full design, covering the problem, architecture, lab, data model, detections, evaluation and risks.

**Architecture decision records** (docs/adr, ADR-0001 to ADR-0018): recorded decisions on the Python version, tooling, severity values, event layout, evidence, findings, incidents, ground-truth format and schema generation.

**Data model** (src/tracehound/models): Pydantic models for events, evidence, findings, incidents and lab scenarios, with shared conventions.

**JSON Schemas** (docs/schemas): generated from the models.

**Tests** (tests): unit tests and fixtures for the models and the schema files.

**Tooling:** uv with a locked environment, Ruff, strict mypy and pre-commit.

## Planned next

Log collection and normalisation, the first hunts, lab-only attack emulation with ground truth, detection scoring, and incident report export.

## Safety

Emulation is intended only for isolated lab environments that you own. Raw evidence, memory images and credentials are never committed (see .gitignore).

## Development

Requires Python 3.11 or newer and uv. Run `uv sync`, then `uv run pytest`, `uv run mypy` and `uv run ruff check`.

## Author

Moosa Thalakkat, Cyber Security and Digital Forensics graduate (First Class, Middlesex University Dubai), holding SC-200, Security+, BTJA and eJPTv2.
