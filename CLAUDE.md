# CLAUDE.md — TraceHound

Persistent instructions for Claude Code sessions in this repository.

## 0. Authoritative specification

- **`docs/TraceHound Complete Technical Blueprint.docx` is the authoritative specification.** This file is only a working summary of it. If they ever disagree, the blueprint wins. Flag the disagreement, don't resolve it silently.
- **Use `docs/blueprint.md` as the normal working reference.** It is a derived, readable Markdown copy of the DOCX (D3). Its header records the SHA-256 of the DOCX it was extracted from.
- **Check the DOCX itself when source verification is needed**: exact wording, a suspected difference between the copy and the DOCX, or a DOCX whose SHA-256 no longer matches the copy's header. The DOCX wins. Never modify the DOCX.
- Section numbers below (§N) refer to the blueprint.
- In `docs/blueprint.md` the four diagrams are not embedded. Each has a placeholder and a derived transcription of its visible labels and arrows, marked "Derived transcription (not source text)". The transcription is not source text.
- To verify against the source, open the DOCX read-only. It is a zip archive: the text is in `word/document.xml`, and the diagrams are `word/media/image1-4.png` (§5 workflow, §7 dependency layers, §12 data flow, §42 final architecture). Extract them to a scratch directory, never into the repository.
- Known gap: §38 refers to "section 39" for the lab-troubleshooting time budget, but the document has no §39. The only effort figure is in §44: about 580 h (420–865 h), or 39 weeks at 15 h/week.
- Keep the blueprint's terminology and British spelling in code, docs and identifiers where they appear: *normalise, behavioural, artefact, finding, hunt, link, sequence, incident, evidence record, ground truth, evidence bundle, evidence vault, parse coverage, unattached findings, benign twin, gaps*.
- **Do not invent requirements or architecture the blueprint does not support.** If something is unspecified, ask the user or propose an ADR. Don't decide it quietly.

## 1. What TraceHound is

> TraceHound is an evidence-first investigation and evaluation engine that reconstructs Windows and Active Directory attacks from telemetry and forensic artefacts and measures its own accuracy against recorded ground truth.

**Central idea (§2):** every conclusion TraceHound draws about an attack must be traceable to evidence, and every claim about how well it detects must be measured against recorded ground truth.

The end-to-end story (§3): attack begins → evidence generated → detection → investigation → correlation → reconstruction → incident → report → **scored against ground truth**. The last step is what separates TraceHound from a hunting script.

The defensible contribution (§28–29) is **measured, evidence-linked attack reconstruction**: link precision and recall, step-level detection with intervals, four separate ATT&CK coverage numbers, and a confirms / contradicts / context evidence model with explicit gaps, all in a reproducible lab. Never claim TraceHound is "the first" or "new" at Sigma hunting, timelines or chain reconstruction. Hayabusa, Chainsaw, Timesketch/Plaso and the Velociraptor methodology already do those. Phrase claims as "a reproducible evaluation of …".

## 2. Non-negotiable engineering principles

1. **Evidence-first investigation.** No event reference means no finding. Every finding cites the exact normalised events behind it. Every timeline entry, incident statement and report sentence links to its evidence. A report cannot be generated with an unreferenced claim (§26). No UI panel may exist that can't name its data source (§25).
2. **Every conclusion is traceable to evidence.** Records refer to each other by ID, so any object can be traced back to the raw event (§31). Every correlation link stores its type, strength and a one-line reason, so an analyst can challenge it (§15).
3. **Detection-quality claims are measured against recorded ground truth.** Never estimate or assert scores. Headline numbers are filled only with measured values (§34). Report proportions with Wilson confidence intervals and raw counts (§23). Keep the four ATT&CK coverage numbers separate (§20). True negatives are not reported. FP rate is per host-hour of benign activity.
4. **Ground-truth separation.** Ground truth is written by the attack runner before analysis, hashed, and stored where analysis code cannot read it. **Only the evaluator reads ground truth.** Detection, hunts, correlation, timeline, incident and report code must never import, open or receive ground truth. `ground_truth_match` lives only in evaluation output, never in the incident record (§19, §22).
5. **Reproducibility.** Raw evidence is immutable. Every stage reads files and writes new files, never editing its input, and is deterministic (fixed seeds). Every output carries `run_id`, `schema_version`, the config hash, and the pinned tool, rule-set and ATT&CK versions. One versioned YAML config is hashed into every run. The lab is built as code, not by hand (§10, §12, §30).
6. **Controlled lab isolation.** All emulation runs only inside the isolated lab (§9, §21, §37). Use only published emulation frameworks (Atomic Red Team, Caldera), never real malware. The blueprint specifies methodology, not exploit steps. Do not write exploit code.
7. **Testing at each development stage.** Every phase has its own tests and definition of done (§32). A change that quietly lowers recall or raises false positives must fail the build (§36).
8. **Avoid unnecessary technologies and scope expansion.** The scope test (§4): *if a feature does not help turn evidence into a verified incident or help measure accuracy, it belongs outside TraceHound.* Every new dependency needs an architecture decision record (§40).
9. **Fail-safe behaviour (§37).** On any parse error, hash mismatch or unknown schema version, the pipeline stops and reports. It never continues with partial or altered data. A stage refuses input with an unknown schema version rather than guessing (§12).
10. **Nothing is silently dropped.** Parse coverage is a first-class output. Unparseable records go to a quarantine file with a reason. Rules that fail to convert are listed. Missing artefacts are recorded as gaps. Unattached findings are listed. Plugins that fail are reported. Invalid steps are counted (§12, §15, §16, §17, §22).
11. **Untrusted input.** Everything TraceHound reads (log text, file names, registry values, memory contents) may be attacker-controlled (§37).
12. **Deterministic core.** Detection, correlation, severity/confidence and scoring are deterministic and testable. No component in the Essential tier may depend on an Optional or Experimental one. The core must run with the SIEM, memory module, UI and LLM all switched off (§6).

## 3. Scope and system boundaries (§2, §4)

| Layer | Contents |
|---|---|
| **Build** (TraceHound owns) | Normalised event schema and loaders; behavioural hunts; correlation engine; evidence store and links; unified timeline; incident model; ground-truth format and scorer; report generator; analyst UI |
| **Consume** (use as-is) | Sigma rules (SigmaHQ, DRL 1.1), ATT&CK STIX data, Atomic Red Team, Caldera, Sysmon, Volatility 3 |
| **Delegate** (library/CLI) | EVTX parsing, Sigma-to-query conversion (pySigma), Plaso super-timelines (only if needed), registry parsing |
| **Exclude** | Log shipping at scale, alert routing, ticketing, response automation, threat-intel feeds, vulnerability scanning, endpoint management, cloud and Linux investigation |

**Explicitly out of scope:** real-time production monitoring at enterprise scale; collecting from thousands of endpoints; blocking, containing or remediating; replacing a SIEM/EDR/SOAR/DFIR suite/TIP; ML detection of unknown malware; Linux/macOS/cloud investigation in the core; attacking anything outside the isolated lab.

**Do not build:** a custom rule syntax (use Sigma), a log shipper (read exported EVTX), a custom memory parser (wrap Volatility 3), a custom ATT&CK matrix (read official STIX), or a custom EVTX parser.

**Not recommended (§35):** a graph database (Neo4j), Kubernetes, multi-tenant deployment, message queues, unsupervised "AI" anomaly detection without ground-truth labels, automatic remediation, or Linux/macOS/cloud investigation.

Keep a **parking-lot list** for ideas outside the current phase instead of building them (§40).

## 4. Architecture

### 4.1 Pipeline (§5): 13 stages in 3 zones

- **Lab (0–2):** 0 Attacker action (the runner writes the ground-truth record *first*) → 1 Telemetry (Windows, Sysmon, PowerShell) → 2 Collection (EVTX, optional memory image, hives, SHA-256 manifest).
- **TraceHound (3–12):** 3 Ingest/parse → 4 Normalise (one schema, UTC) → 5 Storage (Parquet + DuckDB) → 6 Detection (Sigma + hunts → findings) → 7 Behavioural analysis → 8 Correlation (findings → sequences) → 9 Forensic enrichment (artefacts → evidence links) → 10 Timeline → 11 Incident → 12 Report and analyst view.
- **Scoring (13):** Evaluation compares incidents with ground truth. No earlier stage can read ground truth.

### 4.2 Three stores

1. **Evidence vault:** immutable raw artefacts with hashes and a chain-of-custody log. Layout: `evidence/<run-id>/<host>/<artefact-type>/`. Read-only to analysis code; parsers work on copies; hashes are verified on every load.
2. **Event store:** Parquet files queried through DuckDB views. This is the single source of truth for analysis. Partitioned by run and source.
3. **Ground-truth store:** separate, runner-written, unreadable by analysis code.

### 4.3 Components and tiers (§6)

**Essential:** attack runner and ground-truth recorder; collector; ingest and parsers; normaliser and schema; event store; evidence vault; detection engine; behavioural hunt library; correlation engine; ATT&CK mapper and coverage; timeline builder; incident manager; evaluator; report generator; CLI and configuration.
**Recommended:** forensics module (registry, disk, event-log integrity); API; analyst UI (minimal).
**Optional:** memory forensics (Volatility 3, advanced); SIEM (Wazuh) alongside.
**Experimental:** LLM copilot (off by default, built last).

Modules have a single job and exchange **typed records through files**. Each stage consumes files, not other modules' internals (§40). The same code runs from the CLI, the API and the tests (§30).

### 4.4 Build order (§7)

Two contracts come first because everything reads or is scored by them: **the event schema and the ground-truth format.**
Order: schema + ground-truth format (design, tested with fixtures) → lab and telemetry (in parallel) → ingest, normaliser, event store → detection with Sigma → **evaluator at finding level** → behavioural hunts → correlation → timeline → incident manager and report → evaluator at incident level → registry and disk forensics, then evidence linking → API and minimal UI → memory forensics (advanced) → LLM copilot (experimental).
The evaluator is built long before the UI: *a measurable detection engine beats a pretty dashboard.*

## 5. Data contracts (§11, §12, §18, §19, §22, §31)

- **Every record carries `run_id` and `schema_version`.** Every file at a stage boundary carries both. Records refer to each other by ID.
- Objects (§31): Raw event, Normalised event, Detection definition, Finding, Link, Evidence, Attack step (ground truth), Technique, Sequence, Incident, Timeline event, Evaluation result, Report. Key fields and JSON examples are in §18, §19, §21, §22 and §31. Use them as the starting point for schemas.
- Planned schema docs: `docs/schemas/` holds the event, finding, evidence, incident and ground-truth schemas. Pydantic models live in `src/tracehound/models/`.
- **Normalisation requirements (§11):**
  - UTC ISO 8601 timestamps with ms precision or better. Keep the original value and a precision label (`ms`, `s`, `min`, `unknown`).
  - Stable entity keys: host name + SID; user SID + name; process `ProcessGuid` (fallback: host + PID + start time); `LogonId` scoped to its host.
  - One event record per observed fact, keeping the source event ID, record number and file for provenance.
  - Unknown fields are preserved in a raw field, never dropped.
  - A process creation seen by both Sysmon 1 and Security 4688 is stored once and linked to both source events.
  - Schema is ECS-aligned custom subset (e.g. `process.parent.name`). Document deviations.
- **Severity and confidence are separate.** Severity is impact if true. Confidence (low/medium/high) is likelihood it is real, stored *with its basis*. High confidence needs a second independent source or a forensic artefact.
- **Incident fields (§19):** `incident_id`, `run_id`, `title`, `status` (new, triaged, investigating, confirmed, false_positive, closed), `severity`, `confidence`, `time_start`, `time_end`, `hosts`, `users`, `sequence_ids`, `finding_ids`, `evidence_ids`, `techniques` (with pinned ATT&CK version), `stages`, `link_reasons`, `gaps`, `analyst_notes`, `conclusion`, `provenance` (pipeline version, config hash, rule-set version). Human judgement stays separate from machine output. Every status change is logged with who and when.
- **Evidence relation** is one of `confirms`, `contradicts`, `context`. A missing artefact is a recorded gap.
- **Ground-truth step record (§22):** run_id, scenario, variant, step_id, attack_id, technique, host, target_host, user, start_utc, end_utc, activity, exit_status, expected_evidence, expected_detection, validity, `kind` (`attack` | `benign`).

## 6. Methodology summaries

### Detection (§13)
- Three layers all emit the same **finding** record. (1) Rule-based: Sigma compiled to SQL. (2) Behavioural: Python hunts. (3) Correlation-based.
- A **detection** is an automated check with explicit logic. A **hunt** is code with a stated hypothesis, a query, known benign explanations and a rule for when a candidate becomes a finding. A **finding** is one claim citing exact events.
- Every rule or hunt carries an ATT&CK technique ID, reviewed with the rule. It is run against a clean baseline, and its false-positive count is stored with it.
- Allowlist entries need a reason, an owner and an expiry date.
- False negatives are measured with ground truth and variation runs (renamed binary, changed command line).
- pySigma has no verified official DuckDB backend. Budget a thin DuckDB translation layer, or use the SQLite backend as a base and validate on DuckDB, plus a conversion-failure report and rule-coverage test (§8).
- Rule fields are checked against an allow-list. Values are passed as query parameters, never concatenated (§37).

### Behavioural hunting (§14)
- Ask whether activity makes sense *for this entity* (time, user role, host role, process rarity, lineage, network, authentication, repetition, sequences, baselines from clean runs only).
- Keep the library small and high-value: 2–3 hunts in the MVP, 6–9 in the portfolio version. Each one is tested with variation runs and has a measured FP rate. The starter hunt library is listed in §14.

### Correlation (§15)
- Raw events → findings → related findings → attack sequence → incident.
- Link types: Process, Authentication, Network and Evidence are **strong**. User and Host are **medium**. Temporal-only is **weak** and never links on its own. ATT&CK tactic order is a **consistency check only, never a cause of a link**.
- Algorithm: keep strong links. Keep medium links only if a second link supports the pair. Discard weak links unless two other links support them. Connected components become candidate sequences. Order by time, then check tactic order and *flag* inversions.
- Safeguards: hub suppression (from clean baselines); per-link-type time windows; **cross-host links need an authentication or network link**; under-linking is reported as unattached findings.
- Link rules are **data (configuration)**, not scattered code. Entity graph in NetworkX plus SQL joins in DuckDB.

### Forensics (§16, §17)
- Durable artefacts (registry persistence keys, Prefetch, Amcache/Shimcache, MFT/USN, task XML/service config, and event-log integrity via 1102/104 and record-number gaps) become evidence records linked to findings.
- Memory forensics is **advanced and not core**. It is a bounded Volatility 3 adapter with a fixed plugin set and offline symbols. PID alone is never used for matching. Memory-only processes become memory-only findings.

### Timeline (§18)
- Built after correlation. Uses corrected UTC with recorded per-host clock offsets (warn above 1 s). Coarse times are shown as ranges. **Never invent precision.**
- Causal tie-breaks: parent before child, source connection before target logon. Duplicates merge into one entry with multiple sources.
- Navigation in every direction: finding ↔ evidence ↔ timeline event ↔ sequence.

### Incidents (§19)
- A sequence opens an incident if it has ≥2 distinct ATT&CK stages joined by medium-or-better links, OR a high-severity, high-confidence finding, OR a corroborated finding on a DC.
- Sequences merge on a shared strong link. Single low-confidence findings stay in the triage queue.

### ATT&CK (§20)
- ATT&CK is vocabulary and a measurement frame. It is never a source of detections or proof by itself.
- Pin the version in every run (v19 at blueprint time: Defense Evasion split into Stealth and Defense Impairment). Read tactics and techniques from official STIX via mitreattack-python. Never hard-code them.
- Report four numbers, never merged: **tag coverage, test coverage, detection coverage, robust detection**, plus a five-state heatmap.

## 7. Ground truth and evaluation (§21–24)

- **Scenarios** are single files with an objective, techniques, ordered steps (Atomic test or Caldera ability ID), prerequisites, cleanup, and the **expected evidence and expected detections written before the run**. Catalogue: S1 cred access → lateral movement; S2 service/task persistence; S3 Kerberos ticket abuse; S4 log clearing and defence impairment; S5 living-off-the-land chain; S6 benign twin.
- **Execution procedure:** restore snapshots → pre-run checks (logging, clocks within 1 s, channels empty) → start recorder → run steps (record start, end, host, user, command ID, exit status) → optional memory capture → cleanup → collect → post-run expected-evidence check. Missing expected evidence makes the run **invalid, not missed**. Run at least 5 times per scenario/variant. Tool versions and the scenario file are hashed into the run.
- **Validity:** invalid steps are excluded from detection-rate denominators, and the number excluded is always reported.
- **Matching (§22):**
  - TP: same host or target host, same or documented-equivalent technique, and cited events within the step window ± tolerance (default 5 s).
  - FN: a valid step with `expected_detection: true` and no match.
  - FP: matches a benign record, or matches nothing while the run is fully described.
  - Unexplained: adjudicated once by hand and stored as a label.
  - **Fix matching tolerances before running. Never tune them to improve scores.**
- **Latency** is measured on event time (first cited event − step start). Processing latency is reported separately.
- **Metrics (§23):** precision, recall, F1, FP per host-hour, detection latency (median and p90), link precision and recall, step coverage, purity, ordering accuracy, evidence completeness, the four ATT&CK coverage numbers, and processing performance on stated hardware.
- **Experiments:** baseline detection, variation robustness, false-positive baseline, telemetry ablation, correlation ablation, forensic contribution, scale test. Use hold-out scenarios run **after freezing the rule set**, and check against public attack log samples.
- **Comparison (§24):** against rules-only, rules + hunts, Hayabusa and Chainsaw on the same evidence bundles. Use both out-of-the-box and equalised-rule configurations, pinned versions, no post-hoc tuning, and one scoring procedure. Report results even if unfavourable. Do not compare against enterprise EDR/SIEM.

## 8. Technology stack (§8, §41): pin everything, add nothing without an ADR

| Layer | Technology | Tier |
|---|---|---|
| Language | Python 3.11+ (pySigma 2 requires ≥3.11); dev environment pinned to 3.11.9 64-bit (D1) | Required |
| Event store | DuckDB over Parquet | Required |
| Rules | Sigma via pySigma + thin DuckDB translation layer | Required |
| EVTX parsing | Rust-based EVTX parser with JSON output | Required |
| Telemetry | Sysmon (pinned, standalone) + advanced audit policy + PowerShell logging | Required |
| Schemas/config | Pydantic; YAML loaded safely and hashed | Required |
| Correlation | NetworkX | Required |
| ATT&CK | Official STIX + mitreattack-python | Required |
| Emulation | Atomic Red Team (Invoke-AtomicRedTeam) + Caldera | Required |
| Reports | Jinja2 → HTML; WeasyPrint → PDF; plus JSON | Required |
| Quality | pytest, Hypothesis, Ruff, mypy, pre-commit | Required |
| CI | GitHub Actions | Required |
| Dependencies | uv with a hashed lock file | Recommended |
| Lab as code | Packer + Ansible (WinRM) on the existing hypervisor | Recommended |
| Disk/registry artefacts | Registry parsing library + MFT, Prefetch and Amcache parsers | Recommended |
| API | FastAPI (localhost, token auth, viewer/analyst roles) | Recommended |
| UI | React + TypeScript + Vite (six screens plus lab mode) | Recommended |
| Memory | Volatility 3 | Optional |
| Baselines | Hayabusa, Chainsaw (evaluation only) | Optional |
| SIEM | Wazuh (never a dependency) | Optional |
| LLM | One model behind the citation validator (§27), off by default | Experimental |

Versions current at blueprint time (5 Oct 2026): pySigma 2.0.0, DuckDB 1.5.6, Volatility 3 2.28.2, Sysmon 15.22, ATT&CK v19. Pin whatever is current when each is adopted, and re-verify then.

## 9. Lab (§9, §10): reference only until Phase 1 is approved

- Domain `corp.lab` (NetBIOS `CORP`). VMs: DC01 (WS2022), WS01, WS02 (Win11 Ent), SRV01 (WS2022), LNX01 (Ubuntu), ATTACK01 (Caldera), ANALYST01 (Ubuntu: TraceHound, DuckDB, Volatility, UI).
- Accounts: alice, bob, carol (help-desk), dave (server admin), svc-backup (SPN), adm-domain. Intentional weaknesses are documented as lab-only.
- Isolation:
  - One host-only network (e.g. 10.10.10.0/24) with no route to the LAN or internet.
  - No bridged adapters, shared folders or clipboard. Egress is blocked at the hypervisor.
  - A temporary NAT is allowed only on a fresh snapshot for updates, and is removed before any run.
  - Tools come in by virtual disk or ISO.
- Every host uses UTC and syncs time to DC01. Log sizes are raised. Logging is applied by Group Policy from scripts in the repository.
- ANALYST01 holds no domain-admin credentials. The collector uses a dedicated lab account. Lab credentials are never reused elsewhere.
- Evidence leaves victim hosts only through the collector.

## 10. Repository structure (§30)

The blueprint's layout, rooted at this repository:

```
README.md  pyproject.toml  Makefile        # make lab, make run, make eval, make test, make report
docs/  architecture.md methodology.md evaluation.md lab-guide.md
       schemas/  adr/
lab/   packer/ ansible/ gpo/ sysmon/
scenarios/                                 # S1–S6 and variants
rules/ sigma/ (pinned subset + version file)  custom/
src/tracehound/
       cli.py config.py models/ ingest/ normalise/ store/ detect/ hunts/
       correlate/ forensics/ timeline/ incidents/ attack/ groundtruth/
       emulation/ evaluate/ report/templates/ api/ llm/ (optional, off by default)
ui/                                        # React frontend
tests/ unit/ integration/ e2e/ regression/ fixtures/
datasets/                                  # manifests and download scripts only
.github/workflows/ci.yml
```

**Codebase rules:**
- **Raw evidence is never committed.** `.gitignore` blocks evidence and credentials. No real-world data ever, only lab and synthetic data.
- Every external tool version is pinned.
- A change that alters scores requires re-running the evaluation and recording the result. A rule, hunt or threshold change must include a before-and-after scorecard. The score-regression baseline is updated only deliberately, in the same change.
- Design decisions are written as short ADRs in `docs/adr/`.
- Backend code is typed with Pydantic, uses pure functions where possible and has no global state.
- A hunt is a class with an ID, hypothesis, technique, query and benign-explanation list. It is loaded only from the trusted repository.
- Reports are generated, never hand-edited.
- Secrets live in untracked files or environment variables.
- Use safe YAML loading only, and never unpickle untrusted data.
- Auto-escape all attacker-influenced text in templates and UI. Strip control sequences in CLI output. Neutralise formula characters in CSV.
- Abstraction comes only on the second use (§40). Build the MVP slice end to end first.

## 11. Testing requirements (§36)

- Test types: unit, property-based (Hypothesis), parser (golden files and parse-coverage figure), detection (one known match and one near-miss per rule), behavioural-hunt (benign explanation must not trigger), correlation (hand-labelled sets, including a must-not-link case), forensic (a missing artefact becomes a gap), integration (unknown schema versions refused), API (only status and notes writable), end-to-end (golden report), attack replay (stored S1–S6 bundles in CI), score regression (a drop beyond tolerance fails the build), performance, false-positive ceiling, and security (malformed EVTX, huge fields, script or prompt text in logs).
- Pre-commit runs Ruff formatting and linting plus mypy. CI runs the test suites, then attack-replay and score-regression tests.
- Runs are deterministic: fixed seeds, pinned dependencies, config hash in every output.
- Small curated fixtures live in the repo. Large bundles are release artefacts with manifests.
- **Every phase ends with its tests passing and its definition of done met before the next phase starts.**

## 12. Roadmap (§32)

| Phase | Objective | Definition of done |
|---|---|---|
| **0 Foundations** | Fix the contracts and repository: repo, CI, event / finding / incident schemas, ground-truth format, ADR habit, empty pipeline skeleton | Fixtures validate against every schema; CI is green |
| 1 Lab and telemetry | Rebuildable AD lab, collector, evidence bundle format, health check (parallel to 0) | A scripted rebuild yields hosts whose logs contain every required event type |
| 2 Ingest and store | EVTX parsing, normaliser, Parquet/DuckDB, parse-coverage report | A lab bundle loads with parse coverage above 99% for required channels, and every drop is listed |
| 3 Detection and first evaluator | Sigma→SQL layer, findings table, ground-truth recorder, finding-level scorer | S1 and S2 scored; conversion failures listed |
| 4 Behavioural hunts | Hunt framework, baseline builder, 6–9 hunts, benign twin runs | Every hunt has a hypothesis, a benign explanation list and a measured FP rate |
| 5 Correlation | Link proposers, scorer, sequence builder, hub suppression | Link accuracy reported; unattached findings listed |
| 6 Timeline, incidents, reports | Timeline builder, incident manager, HTML and PDF reports | An incident report builds from a run with every statement cited |
| 7 Full evaluation | All §23 experiments, two baseline tools, ATT&CK coverage, hold-outs | Results reproduce from a clean rebuild with one command |
| 8 Forensic artefacts | Vault, registry and disk parsers, evidence linking, S4 | S4 reconstructs after log clearing with artefact evidence |
| 9 API and UI | FastAPI, six screens, lab mode | An analyst can triage, verify and conclude without the CLI |
| 10 Memory (advanced) | Volatility 3 adapter | Memory-confirmed and memory-only findings appear in an incident |
| 11 LLM (experimental) | Citation validator, injection tests | Unsupported-claim rate measured and published |
| 12 Release | Docs, demo video, blog post, tagged release | A stranger can rebuild the lab and reproduce the headline results from the README |

- **MVP (§33)** = phases 0–3 plus a minimal slice of 5 and 6. That means a lab (DC01, two workstations, one server; partly manual), EVTX → schema → DuckDB/Parquet with parse coverage, Sigma detection with a small rule set, S1 ground truth plus the finding-level scorer, correlation with strong links only, one Markdown or HTML incident report with timeline and evidence references, and a README explaining how to rerun S1. *Excluded:* more than 2–3 hunts, forensic parsing, memory, UI, API, LLM, tool comparison, heatmap, and scenarios beyond S1 and S2.
- **Strong Portfolio Version (§34)** = phases 0–9 plus 12. Fully rebuildable lab; S1–S6 with variants and at least 5 runs each; 6–9 hunts; the full link model; registry, Prefetch, Amcache and MFT evidence; the full experiment set with intervals; four coverage numbers and a heatmap; fair comparison with two tools; six screens plus lab mode; CI with regression checks; methodology, ADRs and a limitations section; demo video and tagged release. **If time runs short, drop the interface before dropping evaluation or documentation.**
- Publish the repository after phase 7.

## 13. Failure modes to guard against (§40, §42)

Overengineering. Unnecessary technologies. Scope creep. Weak detection logic that overfits the author's own scenarios. Poor telemetry. Ground truth reconstructed after the fact. Unrealistic evaluation (quiet baselines, tuned tolerances). Excessive false positives. Forensic artefacts parsed but never linked. ATT&CK tags presented as coverage. **Dashboard-first development.** Modules reading each other's internals. A repository only the author can run. Unsupported novelty claims. Drift into SIEM, EDR or SOAR territory. Check proposals against this list.

## 14. How Claude should work here

- Work only within the current approved phase. Do not start the next phase, build lab infrastructure, write detection rules or hunts, or add dependencies unless the user has approved that step.
- Before implementing anything not explicitly specified, stop and ask, or propose an ADR. Don't fill gaps with invented requirements.
- Never let analysis code touch ground truth. Never fabricate scores, estimates or "expected" metrics as results.
- Never commit raw evidence, memory images, EVTX from runs, credentials or secrets.
- Do not install software or change system configuration without the user's approval.
- Each change must keep tests and CI green and add tests for new behaviour.

### Skills

- At the start of each session, follow the Superpowers `using-superpowers` skill when it is available and applicable.
- Use the skill that matches the task:
  - Superpowers `writing-plans` before planning non-trivial implementation work;
  - Superpowers `test-driven-development` for suitable implementation tasks;
  - Superpowers `systematic-debugging` when investigating failures;
  - Superpowers `verification-before-completion` before claiming work is complete;
  - Karpathy `karpathy-guidelines` when writing, reviewing or refactoring code.
- Use other installed skills only when their documented purpose matches the task.
- Report it honestly when a relevant skill is unavailable or cannot be invoked. Never claim a skill was used unless it was actually invoked.
- The blueprint (§0), the accepted ADRs, the user's explicit instructions and the approved phase boundaries take precedence over generic skill guidance.
- Skills never replace manual approval. They do not authorise bypassing permission prompts, installing dependencies, changing configuration, staging, committing, amending, pushing, creating worktrees, spawning subagents, merging branches or finishing branches without the user's explicit approval.

## 15. Current status

- The repository contains the blueprint DOCX, its derived Markdown copy `docs/blueprint.md`, and this file.
- **Phase 0 (Foundations) has started.** Completed so far:
  - Python project and package initialisation (D6):
    - `pyproject.toml`: project metadata, the `uv_build` build backend and the `[tool.uv]` pins. The only runtime dependency is `pydantic>=2.14.0` (ADR-0017). The development tools are in the `dev` group (D7), not runtime dependencies.
    - `.python-version`: pins the interpreter to 3.11.9 (D1).
    - `uv.lock`: includes the hash-verified `uv_build` build constraint.
    - `src/tracehound/`: the package skeleton, `__init__.py` (a docstring) and `py.typed`.
  - Repository policy: `.gitignore` (blocks evidence, credentials, environments and caches) and `.gitattributes` (LF line endings; byte-exact test fixtures).
  - Development tooling (D7): the uv `dev` group in `pyproject.toml` and `uv.lock`, `.pre-commit-config.yaml`, and the smoke test `tests/unit/test_package.py`.
  - Architecture decision records: `docs/adr/` with its README and ADRs 0008–0016 (Accepted), which define the Phase 0 records. ADR-0017 (Pydantic as a runtime dependency) is Accepted and indexed in `docs/adr/README.md`. Pydantic 2.14.0, with `pydantic-core` 2.50.0, is added and locked. Step 4.4 of ADR-0017 enables the Pydantic mypy plugin (`pydantic.mypy`) in `[tool.mypy]`, with its optional settings left at their defaults. ADR-0018 (JSON Schema generation) is Accepted and indexed in `docs/adr/README.md`. ADRs 0001–0007 are reserved for transcribing D1–D7 and are not yet written.
  - First typed model, Task 1: shared model conventions (committed in `372a699`):
    - `src/tracehound/models/__init__.py`: a docstring only.
    - `src/tracehound/models/conventions.py`:
      - `RecordModel`: strict validation, unknown fields rejected, records mutable, assignment not validated.
      - `NonEmptyStr`: a non-empty string, used for IDs.
      - `UtcTimestamp`, the shared timestamp type (ADR-0016 T1; ADR-0018 section V): it accepts only the approved JSON text forms; rejects invalid dates and times, naive values and non-zero offsets; writes canonical `Z` output; and publishes `format: date-time` and `pattern` in both schema modes.
    - `tests/unit/test_model_conventions.py`: 166 tests of these conventions.
  - First typed model, Task 2a: the open-object type and the JSON record reader (committed in `ddcffeb`):
    - `src/tracehound/models/conventions.py` adds:
      - `OpenObject`, the shared open-object type (ADR-0016 section 2): values must be JSON values, and non-finite numbers are rejected at any depth.
      - `validate_json_record(model, text)` (ADR-0018 section V): it rejects a key repeated within any JSON object, at any depth, with `DuplicateKeyError`. It refuses text that `json.loads` cannot parse with `UnparseableRecordError`, keeping the original exception as the cause and never falling back to Pydantic's parser. It then validates the text with the model in JSON mode. It accepts `RecordModel` subclasses only.
      - `DuplicateKeyError` and `UnparseableRecordError`, both subclasses of `ValueError`.
    - `tests/unit/test_model_conventions.py`: 56 tests added, 222 in all.
- A local `.venv` exists, created with `uv sync --locked`, and the pre-commit hook is installed in `.git/hooks/`. Neither is tracked.
- Checks confirmed for Task 1:
  - `uv run --locked pytest`: 167 tests passed.
  - `uv run --locked ruff format --check`: 19 files already formatted.
  - `uv run --locked ruff check`: all checks passed.
  - `uv run --locked mypy`: no issues in 5 source files.
  - `git diff --cached --check`: no whitespace errors in the staged changes.
  - The three pre-commit hooks (`ruff format`, `ruff check`, mypy) passed on commit `372a699`. `pre-commit run --all-files` has not been run since that commit.
- Checks confirmed for Task 2a:
  - `uv run --locked pytest`: 223 tests passed.
  - `uv run --locked ruff format --check`: 19 files already formatted.
  - `uv run --locked ruff check`: all checks passed.
  - `uv run --locked mypy`: no issues in 5 source files.
  - `git diff --cached --check`: no whitespace errors in the staged changes.
  - The three pre-commit hooks passed on commit `ddcffeb`. `pre-commit run --all-files` has still not been run.
- **Phase 0 is not complete.** Pending, each step awaiting explicit user approval:
  - First typed model, Task 2b: the normalised event model (ADR-0009), the event fixtures, and their tests. Fixtures are read through `validate_json_record` (ADR-0018 section V).
  - First typed model, Task 3: the schema generator (ADR-0018 G3), the generated `docs/schemas/event.schema.json`, and the schema sync and consistency tests (ADR-0018 G2, G7).
  - First typed model, Task 4: align ADR-0018 with the implementation. This covers:
    - the section V wording: timestamp text is parsed with `datetime.fromisoformat`, and invalid dates and times are now tested;
    - the Q1 bullet: in JSON input, the checked text is parsed with `datetime.fromisoformat`; custom output applies to JSON only; and writing refuses a timestamp that is not UTC;
    - the generator-module question: record the module name and regeneration command, resolving ADR-0018 open question 2.
  - The remaining Phase 0 deliverables: the finding, evidence, incident, ground-truth (header and step) and scenario models and their schemas (D5), CI, and the empty pipeline skeleton (§32).
- Pending decisions are tracked in conversation and, once made, recorded as ADRs in `docs/adr/`.

### Approved decisions (to be transcribed into ADRs when `docs/adr/` exists)

- **D1 (2026-10-05): Python 3.11.9, 64-bit, for the development environment.** It meets the blueprint's Python 3.11+ requirement (§8, §41) and is the last 3.11 release with a Windows installer. The user installs and verifies it. Claude must not install Python.
- **D2 (2026-10-05): Git setup.**
  - The default branch is `main`.
  - The initial commit contains only the blueprint DOCX and CLAUDE.md.
  - **No GitHub remote is configured yet.** Do not add one or push anywhere without explicit approval.
  - The repository stays private during development. Public release is decided after Phase 7 (§32).
- **D3 (2026-10-05): Blueprint documentation.**
  - `docs/blueprint.md` is the derived, readable working copy of the blueprint.
  - `docs/TraceHound Complete Technical Blueprint.docx` remains the authoritative source. **The DOCX must not be modified.**
  - The derived copy never replaces or overrides the DOCX, and it is not edited to change the specification.
- **D4 (2026-10-06): Schema source of truth.**
  - Pydantic models are the source of truth for schemas.
  - The files in `docs/schemas/` are JSON Schema generated from the Pydantic models and are never edited by hand. A test fails if a generated file differs from the models.
- **D5 (2026-10-06): Phase 0 schema scope.**
  - Phase 0 schemas cover event, finding, evidence, incident, ground-truth and scenario records.
  - Link, sequence, timeline and evaluation-result schemas are deferred to their later phases.
- **D6 (2026-10-06): Build backend and uv pinning.**
  - The build backend is `uv_build==0.12.23`. It is a build-time requirement only, never a runtime dependency. It makes the `src/tracehound/` package (§30) installable and importable by tests, the CLI and the API.
  - `[tool.uv] required-version = "==0.12.23"` pins uv itself.
  - The blueprint's "hashed lock file" (§37, §41) is taken to cover build dependencies too. `uv.lock` does not record `[build-system]` requirements, so `uv_build` is pinned and hash-verified through `[tool.uv] build-constraint-dependencies`. uv records those hashes in `uv.lock`.
  - Hashes come from PyPI and cover only the `win_amd64` wheel (development) and the `manylinux_2_17_x86_64` wheel (CI). Any other platform fails hash verification until its hash is added.
  - Upgrading uv is deliberate: update `required-version`, the `uv_build` pin and its hashes together, then re-lock.
- **D7 (2026-10-06): Development tooling.**
  - The tools are those the blueprint requires (§36, §41): pytest 9.1.1, Hypothesis 6.168.5, Ruff 0.16.10, mypy 2.4.0 and pre-commit 4.6.2. They sit in the uv `dev` dependency group and are never runtime dependencies.
  - `pyproject.toml` holds lower bounds. The exact versions and SHA-256 hashes of every artefact are fixed in `uv.lock`. Every command uses `--locked`, so a stale lock fails instead of re-resolving. Upgrades are deliberate re-locks.
  - pre-commit uses `repo: local` hooks that run `uv run --locked` (`ruff format`, `ruff check`, `mypy`). No separately downloaded hook repositories are used, so the tools stay under the lock's hashes and mypy sees the project's dependencies.
  - pytest runs with `--import-mode=importlib`, `--strict-markers` and `--strict-config`. The Ruff lint rules are `E`, `F`, `W`, `I`, `B`, `UP` and `S`. The `S` rules enforce §37 (unsafe YAML loading, pickle, SQL built from strings), and `S101` is allowed in tests only. mypy runs in strict mode over `src` and `tests`.
  - Deferred: the Hypothesis fixed-seed profile (§36) comes with the first property-based test, and the Pydantic mypy plugin comes with Pydantic.
  - PyYAML is present only as a pre-commit dependency in the dev group. It does not decide the runtime YAML library, which still needs an ADR.
