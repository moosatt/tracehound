<!--
  DERIVED FILE. Do not edit to change the specification.
  Source: docs/TraceHound Complete Technical Blueprint.docx
  Source SHA-256: e286f8f1b1e3d850adc2098c6b10a85cc3cff75fd61bafbcd4bfe2fc109098b3
  Extracted: 2026-10-05
-->

> **Derived, non-authoritative copy.** This file is a Markdown extraction of
> [`docs/TraceHound Complete Technical Blueprint.docx`](TraceHound%20Complete%20Technical%20Blueprint.docx),
> which remains the **authoritative specification** for TraceHound. If this copy and the DOCX
> ever differ, the DOCX wins. This copy must not replace or override it. Any change to the
> specification is made in the DOCX, and this file is re-extracted (check the source SHA-256 above).
>
> Extraction notes: text, headings, lists, tables, inline formatting, code blocks and hyperlinks
> are carried over from the DOCX. The four diagrams are **not embedded**. At each diagram's
> position there is a placeholder with its location inside the DOCX and a plain-text
> transcription of its visible labels and arrows, marked "Derived transcription (not source text)". The DOCX has no section 39; numbering
> jumps from 38 to 40 in the source as well.

---

# TraceHound: Complete Technical Blueprint

Oct 5, 2026 · @Moosa

## 1. TraceHound in plain language

TraceHound turns the logs and forensic traces of a Windows attack into one evidence-backed story of what the attacker did, in what order, and how sure we are.

1. **What it is.** A defensive investigation engine for Windows and Active Directory. It reads telemetry, flags suspicious behaviour, links related activity into an attack sequence, and attaches forensic evidence to each step.
2. **The problem it solves.** Analysts receive many isolated alerts. Each says one thing ("a service was created") but none says "this is one attack". Building that story by hand takes hours and depends on who is on shift.
3. **Why it matters.** The time between first attacker action and the analyst understanding it decides how much damage is done. Most teams also cannot say how much of what attackers do their detection actually sees.
4. **Who uses it.** SOC analysts (tier 1 and 2), threat hunters, DFIR investigators and detection engineers. In this project, the builder uses it to prove skills and a reviewer uses it to judge them.
5. **What happens when an attacker acts.** Example: on workstation WS01 an attacker reads credentials out of the LSASS process, then uses them to log on to server SRV01 and installs a service there.
6. **What TraceHound observes.** The traces those actions leave: process creation, access to LSASS, logon events, service installs and Kerberos activity, recorded by Sysmon and Windows auditing, plus an optional memory image of the host.
7. **How it notices something suspicious.** Detection rules and behavioural hunts run over the normalised events. A hunt asks a precise question ("did a non-system process open LSASS with read access?") and yields a **finding** that points at the exact events.
8. **How it determines what happened.** Each finding keeps links to its raw events and is enriched with context: parent process, command line, user, host and logon session.
9. **How it connects separate events.** Findings are joined when they share a host, user, process lineage, logon session, network connection or a short time window. The LSASS access on WS01 and the logon from WS01 to SRV01 with the same account minutes later become one chain.
10. **How it investigates evidence.** From any finding the analyst can open the raw log lines and, where collected, memory, registry or disk artefacts that confirm or contradict it.
11. **How it reconstructs the attack.** Events from all sources are placed on one timeline, grouped by ATT&CK stage, and given a confidence level based on how many independent sources agree.
12. **What the analyst sees.** An incident: title, severity, confidence, affected hosts and users, an ordered timeline, ATT&CK techniques, and a link from every statement to its evidence.
13. **The final output.** An incident report (readable HTML or PDF, plus machine-readable JSON). In lab runs it also produces a scorecard: which planted attack steps were found, how fast, and with how many false alarms.

## 2. Purpose and central idea

**Central idea: every conclusion TraceHound draws about an attack must be traceable to evidence, and every claim about how well it detects must be measured against recorded ground truth.**

That sentence is also the main design review of the original concept. A "hunt engine with a dashboard" is common. A system that proves what it found, shows the evidence, and scores itself against what really happened is much rarer and is the part worth building.

**Problem.** Windows and Active Directory attacks leave scattered traces across event logs, process telemetry, authentication records and memory. Detection tools alert on single events; investigators must manually link them.

**Motivation.** Link evidence faster, state confidence honestly, and show measured detection quality instead of claims.

**Intended outcome.** Given telemetry and optional forensic artefacts from an isolated lab, TraceHound outputs ranked incidents, each with a timeline, ATT&CK techniques, supporting evidence and a confidence rating, plus an evaluation report comparing output with ground truth.

**Why Windows and Active Directory.** It is the most attacked enterprise environment, it has the richest free telemetry (Sysmon, Security log, PowerShell logs), its attack techniques are well documented in ATT&CK, and it can be reproduced in a small lab.

**What TraceHound does not attempt**

- Real-time production monitoring at enterprise scale
- Collecting data from thousands of endpoints (it consumes collected data)
- Blocking, containing or remediating attacks
- Replacing a SIEM, EDR, SOAR, DFIR suite or threat-intelligence platform
- Detecting unknown malware by machine learning
- Linux, macOS or cloud investigation in the core version
- Attacking anything outside the isolated lab

**One-sentence definition.** TraceHound is an evidence-first investigation and evaluation engine that reconstructs Windows and Active Directory attacks from telemetry and forensic artefacts and measures its own accuracy against recorded ground truth.

**Short GitHub description.** Evidence-first threat hunting, forensic correlation and attack reconstruction for Windows and Active Directory, scored against reproducible attack emulation.

**Professional CV / portfolio description.** Designed and built TraceHound, a Python-based investigation engine that ingests Windows and Sysmon telemetry and memory artefacts, applies Sigma and behavioural hunts mapped to MITRE ATT&CK, correlates findings into incidents with evidence-linked timelines, and quantifies detection rate, latency and false positives against ground-truthed Atomic Red Team and Caldera emulations in an isolated AD lab.

## 3. Project vision

When finished, one command replays a lab attack and produces an incident that a SOC analyst can triage in minutes and a DFIR investigator can verify line by line. The running example below is used throughout this document.

**Example attack (lab only).** Phishing-style foothold on WS01 as user `alice` → credential access on WS01 → lateral movement to SRV01 with a stolen credential → persistence on SRV01 → log clearing.

| Perspective | What happens |
| --- | --- |
| Attacker | Runs a scripted emulation (Atomic Red Team or Caldera) inside the isolated lab. Each step is recorded in the ground-truth file. |
| Environment | Windows and Sysmon generate process, network, registry, authentication and PowerShell events. The host can be memory-imaged after the run. |
| TraceHound | Collects and normalises logs, runs rules and behavioural hunts, links findings into an attack sequence, adds forensic evidence, builds a timeline and opens an incident. |
| SOC analyst | Opens the incident queue, sees one high-severity incident instead of dozens of alerts, reads the summary and timeline, and decides to escalate. |
| DFIR investigator | Opens each timeline step, views the raw events and memory or registry artefacts behind it, confirms or rejects it, and records conclusions. |
| Evaluator (the builder) | Compares output with ground truth: which steps were detected, how long each took, how many false alarms, how complete the reconstruction is. |

**The complete story:** attack begins → evidence generated → detection → investigation → correlation → reconstruction → incident → report → scored against ground truth.

The last step is what separates TraceHound from a hunting script: the system knows what really happened, so it can say how well it did.

## 4. System boundaries

TraceHound owns **investigation logic and evaluation**: turning evidence into reconstructed incidents and measuring accuracy. Everything else is consumed from mature tools.

| Layer | What | Examples |
| --- | --- | --- |
| **Build (TraceHound owns)** | Normalised event schema and loaders; behavioural hunts; the correlation engine; the evidence store and links; the unified timeline; the incident model; the ground-truth format and scorer; the report generator; the analyst UI | Core of the project |
| **Consume (use as-is)** | Detection rule format and community rules; ATT&CK data; attack emulation; telemetry generation; memory analysis framework | Sigma rules, ATT&CK STIX data, Atomic Red Team, Caldera, Sysmon, Volatility 3 |
| **Delegate (call as a library or CLI)** | EVTX parsing; Sigma-to-query conversion; super-timeline generation for disk artefacts; registry parsing | EVTX parsers, pySigma, Plaso, regipy-style libraries |
| **Exclude (out of scope)** | Log shipping at scale, alert routing, ticketing, response automation, threat-intel feeds, vulnerability scanning, endpoint management, cloud and Linux investigation | SIEM, SOAR, EDR, TIP, scanner, MDM |

**Why this boundary.** Re-implementing an EVTX parser, a rule language or a memory-analysis framework adds months of work and no differentiation. The unrealistic version of this project tries to be a SIEM plus an EDR plus a DFIR suite; the defensible version is the layer above them that correlates, verifies and measures.

**Duplication to avoid.** A custom rule syntax (use Sigma), a custom log shipper (read exported EVTX, optionally via Wazuh or Windows Event Forwarding), a custom memory parser (wrap Volatility 3), a custom ATT&CK matrix (read the official data).

**Rule of thumb for scope decisions.** If a feature does not help turn evidence into a verified incident or help measure accuracy, it belongs outside TraceHound.

## 5. End-to-end workflow

The workflow has 13 stages from attacker action to a scored incident. Stages 0 to 2 happen in the lab; stages 3 to 12 are TraceHound; stage 13 closes the loop against ground truth.

<!-- DIAGRAM image1 -->
> **[Diagram not embedded]** `word/media/image1.png` in the DOCX. Alt text: end-to-end workflow · 13 stages in 3 zones
>
> **Derived transcription (not source text):** labels and arrows visible in the diagram only.
>
> - 0 Attacker action / attack runner
> - 1 Telemetry / Windows and Sysmon
> - 2 Collection / collector, hashes
> - 3 Parse events / EVTX parser
> - 4 Normalise / common schema
> - 5 Storage / Parquet and DuckDB
> - 6 Detection / Sigma rules, hunts
> - 7 Behaviour / sequence analysis
> - 8 Correlation / entity links
> - 9 Forensics / artefact evidence
> - 10 Timeline / merged, ordered
> - 11 Incident / severity, confidence
> - 12 Report and UI / analyst view
> - 13 Scoring / against ground truth
>
> 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13
>

end-to-end workflow · 13 stages in 3 zones

Stages 0 to 2 run in the lab, stages 3 to 12 are TraceHound, and stage 13 scores the result against ground truth that no earlier stage can read.

| # | Stage | What happens and why | Input → output | Component | Depends on | Main failure point |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Attacker action | An emulated technique runs; the runner writes a ground-truth record first | Scenario file → executed activity + ground-truth record | Attack runner | Lab, snapshots | Technique fails silently, so ground truth claims activity that never happened |
| 1 | Telemetry generation | Windows, Sysmon and PowerShell logging record the activity | Activity → events in host logs | Lab hosts | Audit policy, Sysmon config | Logging not enabled, so evidence never exists |
| 2 | Collection | Logs are exported after the run (EVTX files, optional memory image, registry hives) and hashed | Host logs → evidence bundle with SHA-256 manifest | Collector script | Stage 1 | Logs rolled over or cleared before export |
| 3 | Ingestion and parsing | Bundle is verified and EVTX records are parsed to structured rows | Evidence bundle → raw event records | Ingest module | EVTX parser | Corrupt or truncated files; unparsed event types |
| 4 | Normalisation | Fields are mapped to one schema (host, user, process, network, logon) with UTC timestamps | Raw records → normalised events | Normaliser | Schema, field maps | Wrong field mapping silently breaks later detections |
| 5 | Storage | Events are written as Parquet and queried through DuckDB; raw files are kept untouched | Normalised events → queryable event store | Storage layer | Stage 4 | Schema drift between runs |
| 6 | Detection | Sigma rules and custom hunts run over the store and create findings that cite event IDs | Events + rules → findings | Detection engine | Stage 5, rule set | Rules that do not fit the telemetry produce nothing or too much |
| 7 | Behavioural analysis | Sequence and statistical hunts look at process lineage, rare parents, logon patterns | Events → behavioural findings | Hunt library | Stage 5 | Baseline too thin, so false positives |
| 8 | Correlation | Findings are linked by host, user, logon session, process tree, network and time into attack sequences | Findings → sequences (graph) | Correlation engine | Stages 6 and 7 | Over-linking merges unrelated activity; under-linking splits one attack |
| 9 | Forensic enrichment | Memory, registry and disk artefacts are matched to findings as confirming or contradicting evidence | Artefacts + findings → evidence links | Forensics module | Stage 2 artefacts | Artefact missing or symbols unavailable |
| 10 | Timeline | All events and evidence are placed on one ordered timeline with source and confidence | Sequences + evidence → timeline | Timeline builder | Stages 8 and 9 | Clock skew between hosts |
| 11 | Incident | A sequence above a threshold becomes an incident with severity, confidence, hosts, users and techniques | Timeline → incident record | Incident manager | Stage 10 | Threshold wrong: too many or too few incidents |
| 12 | Report and analyst view | The analyst triages, drills from conclusion to evidence, and exports a report | Incident → UI view + report files | UI and report generator | Stage 11 | Conclusions without a visible evidence link |
| 13 | Evaluation | Output is compared with ground truth to score detection, latency, false positives and reconstruction accuracy | Incidents + ground truth → scorecard | Evaluator | Stages 0 and 11 | Ground truth too coarse to score fairly |

**What the analyst understands at the end:** what happened, on which hosts, in what order, why TraceHound believes it (each step links to evidence), and how confident it is. A written rationale accompanies each correlation link so the conclusion can be challenged rather than trusted.

## 6. System architecture

TraceHound is a pipeline of small modules around one shared event store and one evidence vault. Each module has a single job and communicates through files and typed records, which keeps it testable by one person. The diagram of how these fit together is in section 42; this section defines every component.

| Component | What it is and why it is needed | Receives → produces | Talks to | If it fails | Tier |
| --- | --- | --- | --- | --- | --- |
| Attack runner and ground-truth recorder | Runs scenarios in the lab and writes what really happened. Without it nothing can be scored | Scenario file → ground-truth record | Lab hosts, evaluator | No scoring, only unverified detections | Essential |
| Collector | Exports logs and artefacts from lab hosts and hashes them | Hosts → evidence bundle + manifest | Hosts, evidence vault | No data; gaps in the evidence chain | Essential |
| Ingest and parsers | Reads EVTX and other artefacts into structured records | Bundle → raw records | Vault, normaliser | Events missing; reported as parse coverage | Essential |
| Normaliser and schema | Maps all sources to one event schema with UTC time | Raw records → normalised events | Event store | Detections run on wrong fields | Essential |
| Event store | Parquet files queried with DuckDB; the single source of truth for analysis | Normalised events → query results | Detection, hunts, timeline | Nothing can be analysed | Essential |
| Evidence vault | Immutable raw artefacts with hashes and a chain-of-custody log | Bundles → artefact references | Collector, forensics, reports | Evidence cannot be verified | Essential |
| Detection engine | Runs Sigma rules, converted to queries, over the store | Events + rules → findings | Event store, ATT&CK mapper | Rule-based detection lost; hunts still run | Essential |
| Behavioural hunt library | Python hunts using sequence, lineage and rarity | Events → findings | Event store | Behavioural detections lost | Essential |
| Correlation engine | Links findings into attack sequences by shared entities and time | Findings → sequences with link reasons | Detection, hunts, timeline | Alerts stay isolated | Essential |
| ATT&CK mapper and coverage | Attaches techniques to findings and computes measured coverage | Findings + ATT&CK data → tagged findings, coverage | Detection, evaluator | Reports lose technique context | Essential |
| Forensics module (registry, disk, event-log integrity) | Extracts durable artefacts that survive log clearing | Hives, MFT, prefetch → evidence records | Vault, timeline | Log-clearing attacks go unconfirmed | Recommended |
| Memory forensics module | Wraps Volatility 3 for process, network and injection evidence | Memory image → evidence records | Vault, timeline | Memory-only evidence lost | Optional (advanced) |
| Timeline builder | Merges events and evidence into one ordered, attributed timeline | Sequences + evidence → timeline | Correlation, forensics | No single story | Essential |
| Incident manager | Opens incidents, scores severity and confidence, tracks status | Timeline → incident records | Timeline, reports, UI | No unit of work for analysts | Essential |
| Evaluator | Compares incidents with ground truth and computes metrics | Incidents + ground truth → scorecard | Runner, incident manager | Cannot prove effectiveness | Essential |
| Report generator | Produces the incident report and the evaluation report | Incident, scorecard → HTML, PDF, JSON | Incident manager | No shareable output | Essential |
| CLI and configuration | One command per workflow (ingest, hunt, correlate, evaluate, report) with versioned config | Config → runs | All modules | Hard to reproduce results | Essential |
| API | Local REST layer over incidents, findings and evidence | Queries → JSON | UI, CLI | UI cannot read data | Recommended |
| Analyst UI | Investigation-first web interface | API data → triage and drill-down views | API | Falls back to reports and CLI | Recommended (minimal) |
| SIEM (Wazuh or Elastic) | Realism and live collection beside TraceHound; not required | Host logs → forwarded logs | Collector | Only reduces realism | Optional |
| LLM copilot | Explains findings from cited evidence only | Incident + evidence → explanation | API, vault | None, since the core never depends on it | Experimental |

**Ordering rule.** No component in the Essential tier depends on an Optional or Experimental one. The core system must run with the SIEM, memory module, UI and LLM all switched off.

## 7. Component dependencies and build order

The build order below is derived from data flow, not preference: a component cannot be built properly until the data it consumes has a fixed shape. Two contracts therefore come first, the **event schema** and the **ground-truth format**, because every other component reads or is scored by them.

<!-- DIAGRAM image2 -->
> **[Diagram not embedded]** `word/media/image2.png` in the DOCX. Alt text: dependency layers · 6 bands
>
> **Derived transcription (not source text):** labels and arrows visible in the diagram only.
>
> - Lab
> - Sysmon
> - Windows event logs
> - Packer + Ansible
> - Emulation
> - Atomic Red Team
> - Caldera
> - Parse and store
> - EVTX parser (Rust)
> - Pydantic
> - DuckDB + Parquet
> - Detect and map
> - pySigma
> - SigmaHQ rules
> - ATT&CK STIX
> - mitreattack-python
> - Correlate, report
> - NetworkX
> - Jinja2
> - WeasyPrint
> - FastAPI
> - React + Vite
> - Optional add-ons
> - Volatility 3
> - Hayabusa, Chainsaw
> - Wazuh
> - LLM
>
> Lab → Emulation → Parse and store → Detect and map → Correlate, report → Optional add-ons
>

dependency layers · 6 bands

Each band depends only on the band above it, so any single tool can be swapped without touching the layers around it.

| Component | Needs first | Can be mocked with | Integrates |
| --- | --- | --- | --- |
| Event schema | Nothing | n/a | Day one |
| Ground-truth format and runner | Event schema (for expected evidence) | Hand-written ground-truth files | Once the lab runs |
| Lab and telemetry | Nothing | Public sample EVTX attack datasets | Parallel to schema work |
| Ingest and normaliser | Schema | Sample EVTX files | After schema |
| Event store | Normalised events | A few thousand fixture events | After ingest |
| Detection engine | Store, schema | Fixture events with known matches | After store |
| Evaluator (finding level) | Ground-truth format, findings | Fixture findings | Right after detection |
| Behavioural hunts | Store | Fixture event sequences | After store |
| Correlation engine | Findings with entity fields | Findings JSON written by hand | After detection and hunts |
| Timeline builder | Correlation output | Fixture sequences | After correlation |
| Incident manager | Timeline | Fixture timeline | After timeline |
| Report generator | Incident records | Fixture incident | After incident model |
| Evaluator (incident level) | Incidents | Fixture incidents | After incident manager |
| Forensics: registry and disk | Evidence vault, schema | Sample hives and artefacts | Independent until linking |
| Evidence linking | Findings and forensic records | Fixture links | After both exist |
| API | Incident store | Fixture data | After incident model |
| Analyst UI | API | Mock API server | Last core item |
| Memory forensics | Vault, evidence schema | A downloaded memory sample | After core is stable |
| LLM copilot | API, evidence links | n/a | Last, optional |

**What can be built independently:** the lab, the schema, the ground-truth format, registry and disk parsing, and the report templates.

**What must wait:** correlation needs real findings; the incident model needs correlation output; the UI needs the API; scoring at incident level needs incidents.

**Recommended development order**

1. Event schema and ground-truth format (design only, tested with fixtures)
2. Lab and telemetry, in parallel
3. Ingest, normaliser and event store
4. Detection engine with Sigma rules
5. Evaluator at finding level, so every later change can be measured
6. Behavioural hunts
7. Correlation engine
8. Timeline builder
9. Incident manager and report generator
10. Evaluator at incident level
11. Registry and disk forensics, then evidence linking
12. API and minimal analyst UI
13. Memory forensics (advanced)
14. LLM copilot (experimental)

**Key decision.** The evaluator is built at step 5, long before the UI. A measurable detection engine beats a pretty dashboard, and every later feature can then be judged by whether the scores improve.

## 8. Technology selection

The stack is chosen from the requirements above: a single developer, files and SQL instead of servers, reproducible runs, and a clean split between mature external tools and original logic. Version facts were checked on 5 October 2026 against the linked pages; other tool characteristics come from general knowledge and should be confirmed when each tool is installed.

| Need | Choice | Main alternatives | Why this one | Cost or risk | Tier |
| --- | --- | --- | --- | --- | --- |
| Core language | Python 3.11+ | Go, Rust, TypeScript | The DFIR ecosystem (Volatility, Plaso, Sigma tooling) is Python; fast to iterate; [pySigma 2.0.0](https://pypi.org/project/pySigma/) needs Python 3.11 or later | Slower than Rust on very large logs; acceptable at lab scale | Essential |
| Event store and query | [DuckDB](https://pypi.org/project/duckdb/) (1.5.6, 28 Sep 2026) over Parquet | SQLite, Elasticsearch or OpenSearch, ClickHouse, PostgreSQL | In-process, no server, fast columnar analytics, full SQL for hunts, MIT licence | Not a live-ingest database; fine for batch analysis | Essential |
| Rule language | Sigma, via pySigma | Custom YAML, KQL, SPL | Community standard with thousands of rules under the Detection Rule License 1.1 ([SigmaHQ](https://github.com/SigmaHQ/sigma)) | No verified official DuckDB backend: use the SQLite backend as a base and validate on DuckDB, or write a thin backend (a real task, see below) | Essential |
| EVTX parsing | A compiled EVTX parser (Rust-based `evtx` tooling) with JSON output | python-evtx (pure Python), Chainsaw, Hayabusa | Parsing speed matters once logs reach millions of records | Extra binary dependency | Essential |
| Telemetry source | [Sysmon](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) 15.22 (10 Sep 2026) with a maintained community config | Native Sysmon in Windows 11, EDR telemetry | Records process creation, network, process access, registry, DNS and file events | Microsoft announced [native Sysmon in Windows 11 Insider builds](https://www.bleepingcomputer.com/news/microsoft/microsoft-rolls-out-native-windows-11-sysmon-security-monitoring/) (Feb 2026) with no general release date in that report, so use the standalone tool | Essential |
| Event schema | ECS-aligned custom subset | OCSF, fully custom | Familiar field names (`process.parent.name`) and existing Sigma field mappings | Must document deviations | Essential |
| Correlation | Entity graph in NetworkX plus SQL joins in DuckDB | Neo4j, a rules engine | No server; graph size at lab scale fits in memory | Revisit if data grows 100x | Essential |
| ATT&CK data | Official STIX data (v19, 28 Apr 2026) read with `mitreattack-python` | Hand-copied technique lists | Always matches a pinned version; [v19 split Defense Evasion into Stealth and Defense Impairment](https://attack.mitre.org/resources/updates/updates-april-2026/) | Tactic names change between versions, so pin the version in every run | Essential |
| Attack emulation | Atomic Red Team (via Invoke-AtomicRedTeam) for single techniques; [Caldera](https://caldera.readthedocs.io/en/latest/) for multi-step chains | Stratus Red Team (cloud-focused), manual scripts | Atomics map one test to one technique, good for scoring; Caldera gives realistic chains | Both need careful ground-truth capture | Essential |
| Memory forensics | [Volatility 3](https://pypi.org/project/volatility3/) (2.28.2, 17 Sep 2026) | MemProcFS, vendor tools | Standard framework, scriptable, Python | Needs matching symbol tables; steep learning curve | Optional |
| Registry and disk artefacts | Registry parsing library plus MFT and prefetch parsers; Plaso only if a full super-timeline is needed | Plaso for everything | Targeted artefacts are enough for the incident story | Plaso is heavy to operate | Recommended |
| API | FastAPI | Flask, Django | Typed models, auto-generated docs | None significant | Recommended |
| UI | React with TypeScript and Vite | Server-rendered pages, Streamlit | Best fit for drill-down investigation views | Frontend time; keep it minimal | Recommended |
| Reports | Jinja2 templates to HTML, PDF via WeasyPrint | LaTeX, Word | Reproducible and diff-friendly | PDF layout tuning | Essential |
| Lab as code | Packer and Ansible (WinRM) on the chosen hypervisor, plus VM snapshots | Manual setup | Rebuildable lab is what makes results reproducible | Windows automation is fiddly; budget real time | Recommended |
| Quality | pytest, Ruff, mypy, GitHub Actions | None | Standard and light | None | Essential |
| SIEM beside the system | Wazuh | Elastic, Splunk | Free, shows integration | Operations overhead | Optional |

**Assumptions challenged**

- **"DuckDB plus Sigma" is not a ready-made pairing.** Sigma rules compile to a backend's query language. Budget one to two weeks for a thin DuckDB translation layer and a rule-coverage test, or restrict the first version to the rule subset the SQLite backend handles.
- **Do not write a log shipper.** Reading exported EVTX is enough for lab research and keeps the project honest about scope.
- **Avoid a graph database.** Neo4j adds an operational dependency without improving the correlation logic at this scale.
- **Wazuh is not core.** It adds realism but also a second source of truth to explain.

**Other tools worth knowing** but not adopted as dependencies: [Hayabusa](https://github.com/Yamato-Security/hayabusa) and [Chainsaw](https://github.com/WithSecureLabs/chainsaw) (used as comparison baselines in section 24), [Velociraptor](https://github.com/velocidex/velociraptor/releases) (0.77.1, 23 Jun 2026), and [Timesketch](https://github.com/google/timesketch) for collaborative timelines.

## 9. Lab and environment

The lab is a small, fully isolated enterprise: one domain, two workstations, one member server, one Linux server, plus an attacker and an analysis machine. It is deliberately small so every run is reproducible, but it has enough hosts for credential theft, lateral movement and persistence to leave cross-host traces.

| VM | OS | Role | Why it exists | Data it generates | vCPU / RAM |
| --- | --- | --- | --- | --- | --- |
| DC01 | Windows Server 2022 (evaluation) | Domain controller, DNS, time source | Authentication and directory activity; Kerberos and AD attacks happen here | Security log (logons, Kerberos, directory changes), DNS, Sysmon | 2 / 4 GB |
| WS01 | Windows 11 Enterprise (evaluation) | Standard user workstation | Foothold and credential access | Sysmon, Security, PowerShell logs | 2 / 4 GB |
| WS02 | Windows 11 Enterprise (evaluation) | Second workstation | Peer-to-peer lateral movement | Sysmon, Security logs | 2 / 4 GB |
| SRV01 | Windows Server 2022 (evaluation) | Member server (file and web) | Lateral movement target; service and scheduled-task persistence | Sysmon, Security, service and task logs | 2 / 4 GB |
| LNX01 | Ubuntu Server | Linux server with SSH | Mixed-OS pivot and a non-Windows log source | auth.log, optional audit logs | 1 / 2 GB |
| ATTACK01 | Ubuntu or Kali | Caldera server and emulation controller | Runs multi-step operations and records ground truth | Caldera operation logs | 2 / 4 GB |
| ANALYST01 | Ubuntu | TraceHound, DuckDB store, Volatility 3, UI | Keeps analysis tooling off the victim hosts | Reports, store, evidence vault | 4 / 16 GB |

**Network and isolation**

- One virtual network (for example 10.10.10.0/24) with no route to the host LAN or the internet.
- No bridged adapters, shared folders or clipboard sharing. Move tools in with a virtual disk or ISO.
- A temporary NAT adapter is allowed only on a freshly restored snapshot for updates, and is removed before any emulation run.
- Every host takes time from DC01, because timeline accuracy depends on clocks that agree.

**Infrastructure**

- Hypervisor: Proxmox, VMware Workstation or Hyper-V. Choose the one already installed; features are not the deciding factor.
- Baseline snapshot per VM after configuration; restore before every run so runs are comparable.
- Evidence leaves victim hosts only through the collector, never by logging in to analysis tools on them.

**Host machine.** About 40 GB of RAM in total for the VMs above, so a 64 GB host is comfortable and 32 GB works if ANALYST01 gets 8 GB and LNX01 is powered off when unused. See section 38.

## 10. Windows and Active Directory design

The domain is built to look like a plausible small company with a few realistic weaknesses, so that common attack paths exist for emulation and so that the evidence they leave can be studied. All weaknesses stay inside the isolated lab and are documented in the repository as intentional.

**Domain structure.** One forest and one domain (`corp.lab`, NetBIOS `CORP`), single DC01, with organisational units: `Workstations`, `Servers`, `Users`, `Admins`, `ServiceAccounts`.

| Account | Type | Memberships | Purpose in the lab |
| --- | --- | --- | --- |
| alice | Standard user | Finance | Typical victim at WS01 |
| bob | Standard user | Finance | Second user at WS02 |
| carol | Help-desk | Helpdesk, local admin on workstations | Realistic over-privilege that enables lateral movement |
| dave | Server administrator | ServerAdmins, local admin on SRV01 | Privileged account with sessions on a server |
| svc-backup | Service account | Backup operators on SRV01, has an SPN | Service-account abuse scenarios (lab-only weak password policy) |
| adm-domain | Domain admin | Domain Admins | Used rarely and interactively on SRV01 once, so privileged credentials exist in memory to detect misuse of |

**Computers and services**

- WS01 and WS02: domain-joined Windows 11, RDP and WinRM enabled for administration.
- SRV01: file share and a small web service; SMB, RDP and WinRM enabled.
- DC01: AD DS and DNS; time source for the domain.
- Authentication: Kerberos with NTLM still permitted, so both families of logon event appear.

**Windows security configuration**

- Microsoft Defender configuration is a documented experiment variable: runs are repeated with it on and off, and Defender operational logs are collected either way.
- Local administrator password handling is left in a legacy state on one workstation on purpose, and recorded in the scenario notes.

**Logging configuration (applied by Group Policy)**

- Advanced audit policy: Account Logon (Kerberos authentication and service tickets), Logon/Logoff, Account Management, Directory Service Changes, Detailed Tracking (process creation with command line, process termination), Object Access (file shares), Policy Change, Privilege Use, System.
- Process command-line auditing enabled, so Security event 4688 carries the full command line.
- PowerShell: script block logging, module logging and transcription to a protected share.
- Sysmon on every Windows host with one pinned, version-controlled configuration.
- Event log sizes raised well above defaults (Security, Sysmon and PowerShell logs), so a full scenario never rolls over before collection.
- Every host records the same time zone (UTC) and syncs to DC01.

**Design rule.** The configuration is applied by scripts stored in the repository, not by hand, and a rebuild must produce an equivalent lab. That is what makes any measured result reproducible.

## 11. Data and telemetry

TraceHound needs data that answers four questions about any activity: which process did it, under which logon, from or to which host, and at what time. The sources below are chosen because each answers at least one of these. Event IDs are standard Windows and Sysmon identifiers.

| Source | Key events | Key fields | Why it matters | Tier |
| --- | --- | --- | --- | --- |
| Sysmon (Operational) | 1 process create, 3 network connection, 8 remote thread, 10 process access, 11 file create, 12/13/14 registry, 17/18 pipes, 19/20/21 WMI, 22 DNS, 23 file delete | UtcTime, ProcessGuid, ParentProcessGuid, Image, CommandLine, User, LogonId, Hashes, TargetImage, GrantedAccess, DestinationIp and Port | Best process lineage, the core of behavioural hunting and credential-access detection | Required |
| Security log | 4624/4625 logon and failure, 4634/4647 logoff, 4648 explicit credentials, 4672 special privileges, 4688 process create, 4697 and 4698/4702 service and task, 4720/4728/4732 account and group change, 4768/4769/4771 Kerberos, 4776 NTLM, 5140/5145 shares, 1102 log cleared | LogonType, LogonId, TargetUserName, IpAddress, LogonProcessName, AuthenticationPackageName, ServiceName, TicketEncryptionType | Authentication story and lateral movement; the link between a user, a logon and a host | Required |
| System log | 7045 service installed, 104 log cleared | ServiceName, ImagePath | Persistence and defence-evasion evidence | Required |
| PowerShell Operational | 4103 module, 4104 script block | ScriptBlockText, ScriptBlockId, Path | Script content even when obfuscated at the command line | Required |
| Defender Operational | 1116/1117 detections and actions | ThreatName, Path | Ground-truth cross-check and an additional signal | Recommended |
| Task Scheduler, WMI-Activity, RDP session logs | Task registration and run, WMI subscriptions, RDP session start | TaskName, Operation, Source address | Persistence and remote-access context | Recommended |
| DC directory change events | 5136, 4662 | ObjectDN, AttributeName | AD object modification | Optional |
| Network capture (Zeek or Suricata) | Connections, DNS, SMB | Ports, bytes, timing | Beaconing and exfiltration; a second source of truth | Optional |
| Linux auth log | SSH logons | User, source | Pivot visibility | Optional |
| Forensic artefacts (not live telemetry) | Registry hives, Prefetch, MFT and USN journal, Amcache and Shimcache, memory image | Execution times, paths, hashes, process lists | Durable evidence that survives log clearing | Recommended / Optional |

**Normalisation requirements**

1. One timestamp format: UTC, ISO 8601, millisecond precision or better, plus the original value kept.
2. Stable entity keys: host name and SID; user SID and name; process `ProcessGuid` (fallback: host + PID + start time); logon `LogonId` scoped to its host.
3. One event record per observed fact, with the source event ID, record number and file kept for provenance.
4. Unknown fields are preserved in a raw field, never dropped.
5. Process creation seen by both Sysmon 1 and Security 4688 is stored once as a process and linked to both source events.

**Cross-source relationships the correlation engine relies on**

- Process → logon: process `LogonId` ties activity to the session that started it.
- Source host → target host: a Sysmon 3 connection on the source matches a 4624 type 3 logon on the target by IP, port and a short time window.
- Explicit credential use: 4648 on the source matches a network logon on the target for the same account.
- Kerberos: a 4769 on the DC matches the service logon on the target host.
- Persistence: 7045 or 4698 matches the process later started by the service or task.

**Deliberately not collected in the core version:** full packet capture, Sysmon image-load events for every process (too noisy), clipboard events, application logs from unrelated software, and any user documents.

## 12. Data pipeline

Every stage reads files written by the previous one and writes new files, never editing its input. Because raw evidence is immutable and every later stage is deterministic, any result can be regenerated from the evidence bundle and the pinned configuration.

<!-- DIAGRAM image3 -->
> **[Diagram not embedded]** `word/media/image3.png` in the DOCX. Alt text: data flow · 12 stages
>
> **Derived transcription (not source text):** labels and arrows visible in the diagram only.
>
> - Raw evidence / EVTX, logs
> - Collector / SHA-256 manifest
> - Evidence vault / read-only copies
> - Parser / EVTX to records
> - Event store / Parquet in DuckDB
> - Detections / Sigma + Python hunts
> - Correlation / entity graph
> - Evidence records / confirm, contradict
> - Timeline / one ordered view
> - Incident / linked findings
> - Report / Jinja2 to PDF, HTML
> - Evaluator / scores vs truth
> - Ground truth / runner-written
>
> - Raw evidence → Collector → Evidence vault → Parser → Event store → Detections → Correlation → Evidence records → Timeline → Incident → Report
> - Incident → Evaluator
> - Ground truth → Evaluator
>

data flow · 12 stages

Read the picture as a snake: the top row ends at the parser, the second row runs back to evidence records, and the third row reaches the incident and its report. The evaluator sits apart because it alone compares the result with ground truth.

| Stage | Input → output (format) | Processing | Error handling | Recovery |
| --- | --- | --- | --- | --- |
| Source | Lab activity → host logs (EVTX) | Windows and Sysmon record events | Collection checks that expected channels exist | Re-run the scenario from a snapshot |
| Collection | Host logs → evidence bundle (EVTX, hives, optional memory image + `manifest.json`) | Export, then SHA-256 hash each file | Missing channel is logged in the manifest | Re-collect; bundle IDs are content hashes |
| Ingestion | Bundle → verified bundle | Verify manifest hashes, register the run | Hash mismatch stops the run | Re-copy the bundle |
| Parsing | EVTX → raw records (JSON Lines) | Parse each record, keep file and record number | Unparseable records go to a quarantine file with the reason | Fix the parser; re-parse from raw |
| Normalisation | Raw records → normalised events (Parquet, schema version in metadata) | Map fields, convert time to UTC, derive entity keys | Records failing mapping are counted and listed in a parse-coverage report | Update field maps; re-run |
| Storage | Parquet → DuckDB views over files | Partition by run and source; build process and logon tables | Schema version check on load | Rebuild views from Parquet |
| Analysis | Store → query results | SQL and Python access for hunts | Query timeouts logged | Narrow the time range |
| Detection | Events + rules → findings (JSON, with event references) | Run converted Sigma rules and hunts; attach ATT&CK technique | Rules that fail to convert are listed, never silently skipped | Fix or exclude the rule with a recorded reason |
| Correlation | Findings → attack sequences (JSON graph with link reasons) | Link by entity and time using documented rules | Links below a confidence floor are kept but flagged | Tune thresholds; re-run |
| Evidence | Artefacts + findings → evidence records (JSON) | Extract artefacts and match them to findings | Missing or unreadable artefacts recorded as gaps | Re-acquire the artefact |
| Timeline | Sequences + evidence → timeline (Parquet) | Merge, order, deduplicate, attribute sources | Clock-skew warnings per host | Apply a recorded offset |
| Incident | Timeline → incident records (JSON) | Group, score severity and confidence | Incidents carry the config hash that produced them | Re-run with the same config to reproduce |
| Report | Incident + scorecard → HTML, PDF, JSON | Render templates | Template errors fail the build | Fix template; re-render |

**Contract at every boundary.** Each file carries a schema version and the run ID. A stage refuses input with an unknown schema version, rather than guessing.

**Parse coverage is a first-class output.** The pipeline reports how many source records became normalised events and how many were dropped, because a detection rate means little if a third of the logs never parsed.

## 13. Detection engine

TraceHound uses three detection layers that all write the same record, a **finding**, so later stages never care how a finding was produced.

**Definitions**

- **Detection:** an automated, repeatable check with explicit logic. If its condition matches, it emits a finding.
- **Hunt:** a hypothesis-driven query that may return candidates needing judgement. In TraceHound a hunt is code with a stated hypothesis, a query, known benign explanations and a rule for when a candidate becomes a finding.
- **Finding:** one claim ("process X read LSASS memory on WS01 at time T") that cites the exact events behind it.

| Layer | What it does | Example | Strength | Weakness |
| --- | --- | --- | --- | --- |
| 1. Rule-based | Sigma rules compiled to SQL; single events or simple counts | Process access to LSASS with read rights from a non-system process | Portable, community-maintained, fast to add | Brittle to renamed tools and altered command lines |
| 2. Behavioural | Python hunts over sequences, lineage and rarity | Office application spawning a script host that makes a network connection | Catches variants a single-event rule misses | Needs context and baselines; more false positives |
| 3. Correlation-based | Links findings across hosts and time | Credential access on WS01 followed by a network logon to SRV01 with the same account | Produces the attack story | Wrong links create misleading stories |

**Context.** Findings are enriched at creation with parent process, command line, user, host role, logon type and whether the same entity has appeared in other findings.

**Severity and confidence are separate.**

- Severity: impact if the finding is true, from the technique class and the asset (a credential theft on the DC outranks one on a workstation).
- Confidence (low, medium, high): how likely the finding is real. It rises with independent corroboration (a second source or a forensic artefact), with the rule's measured precision from baseline runs, and falls on allowlist or known-benign context.

**False positives and negatives**

- Each rule and hunt is run against a clean baseline run of ordinary lab activity, and its false-positive count is stored with it.
- Allowlist entries need a reason, an owner and an expiry date.
- False negatives are measured with ground truth (section 22) and with variation tests: the same technique run with a renamed binary or a changed command line.

**Evidence requirements.** A finding must reference at least one concrete event. A finding rated high confidence needs corroboration from a second independent source or a forensic artefact. No event reference means no finding.

**Architecture decision.** Rules compile to SQL and hunts are Python functions with declared inputs; both write to one `findings` table. Correlation reads only findings plus lookups, which keeps the layers independent and testable.

## 14. Behavioural threat hunting

A behavioural hunt asks whether activity makes sense for the entity doing it, rather than whether one event looks bad. The same event can be routine for an administrator on a server and suspicious from an ordinary user at a workstation.

| Signal | How context is derived | What it adds |
| --- | --- | --- |
| Time | Windows after a trigger event (for example 10 minutes); activity outside the entity's normal hours | Separates sequences from coincidences |
| Users | Account role, usual hosts, usual logon types | Flags a help-desk account suddenly touching servers |
| Hosts | Host role and criticality (workstation, server, DC) | Same action, different severity |
| Processes | Image path, signer, hash, first-seen on the host | Rare or new executables stand out |
| Parent and child | Process lineage from `ProcessGuid` chains | Office application spawning a script host |
| Network | Destination, port, direction, first-seen destination | Unusual remote connections after a suspicious process |
| Authentication | Logon type, package, source host, account | Credential reuse and lateral movement |
| Repetition | Counts and rates per entity per window | Spraying and ticket-request bursts |
| Sequences | Ordered events across sources within a window | Credential access, then remote logon, then service creation |
| Behavioural patterns | Baselines built from clean runs, regularity of intervals | Departures from the lab's normal background |

**Starter hunt library (defensive logic; each states its hypothesis and benign explanations)**

1. A non-system process opens the credential-store process with read rights, and the caller's path is rare for that host.
2. A network logon to a host is followed within minutes by a new service or scheduled task on that host, then a process started from it.
3. One account requests many service tickets with a legacy encryption type in a short window.
4. Many failed logons across several accounts from one source, then a success.
5. One source host or account reaches several distinct hosts by network logon within a window (fan-out).
6. An office or browser process spawns a command interpreter that makes an outbound connection.
7. A new executable (first-seen hash) runs from a user-writable path on a server.
8. A log-cleared event, followed by an unusual drop in event volume from that host.
9. Connections to one destination at near-regular intervals (beaconing-like; needs network data).

**Rule-based versus behavioural**

|  | Rule-based | Behavioural |
| --- | --- | --- |
| Question | Does this event match a known-bad pattern? | Is this activity unusual or sequenced like an attack for this entity? |
| Input | One event or a simple count | Many events, entity history, baseline |
| Best for | Known tools, specific artefacts, quick coverage | Variants, living-off-the-land activity, multi-step behaviour |
| Main risk | Evasion by trivial change | False positives from thin baselines |
| Used in TraceHound for | Broad Sigma coverage and ATT&CK tagging | Priority hunts that feed correlation |

**Where each is used.** Rule-based detections give breadth cheaply and map directly to techniques. Behavioural hunts are limited to a small number of high-value behaviours, each tested with variation runs, because a weak behavioural hunt costs more in false positives than it gains.

## 15. Attack correlation and reconstruction

Correlation is the core capability: it decides which findings belong to the same attack. The progression is **raw events → findings → related findings → attack sequence → incident**, and every step records why it was taken so an analyst can disagree with it.

**Worked example (lab).** Four findings from different hosts and detections:

| Finding | Host | Time (UTC) | Event |
| --- | --- | --- | --- |
| A | WS01 | 10:02:11 | Non-system process reads credential-store memory (Sysmon 10), user alice |
| B | WS01 | 10:05:40 | Same process tree opens an SMB connection to SRV01 (Sysmon 3) |
| C | SRV01 | 10:05:41 | Network logon (type 3) for carol from WS01's address (Security 4624) |
| D | SRV01 | 10:05:48 | New service installed (System 7045), then run from `services.exe` |

A and B are linked by **process lineage** (strong). B and C are linked by **network match**: the source IP and port, the destination, and a time gap of one second (strong). C and D are linked by **same logon session** on SRV01 (strong). A to D together form a plausible progression: credential access, then lateral movement, then execution or persistence.

**Link types and how each is judged**

| Link type | Rule | Strength |
| --- | --- | --- |
| Process | One finding's process is an ancestor or descendant of the other's (via `ProcessGuid` chain) | Strong |
| Authentication | Same `LogonId` on the same host; or explicit credential use on the source matches a network logon on the target | Strong |
| Network | A connection on the source matches a logon or service on the target by address, port and a short window | Strong |
| Evidence | Both findings are confirmed by the same artefact (same file, hive key or memory object) | Strong |
| User | Same account in both findings within the window, on different hosts | Medium |
| Host | Same host within a short window and a consistent attack-stage order | Medium |
| Temporal only | Close in time with no shared entity | Weak: never links on its own |
| ATT&CK | Tactics follow a plausible order | Consistency check only, never the cause of a link |

**Algorithm**

1. Treat each finding as a node and propose links from the table above.
2. Keep strong links; keep medium links only if a second link supports the pair; discard weak links unless two other links support them.
3. Group nodes into connected components. Each component is a candidate attack sequence.
4. Order each sequence by time and check tactic order for plausibility; flag inversions rather than hiding them.
5. Store every link with its type, strength and a one-line reason.

**Guarding against false stories**

- *Hub suppression:* accounts and hosts that appear in many unrelated findings during clean baseline runs (domain admins, service accounts, the DC) lose link weight.
- *Window limits:* a link is only proposed within a configured time window per link type.
- *Cross-host rule:* a link between two hosts requires an authentication or network link. Shared account or shared time is not enough.
- *Under-linking is reported:* findings that remain alone are listed as unattached, so a split attack is visible rather than silent.

**Tested by ground truth.** Because the attack is scripted, the evaluator can measure link precision and recall: how many true step pairs were linked, and how many wrong pairs were.

## 16. Digital forensics subsystem

The forensic subsystem answers a question live telemetry cannot: *what is still true about this machine, even if the logs were cleared or never recorded?* It examines a small set of artefacts that each prove something specific, and links them to findings as confirming, contradicting or contextual evidence.

**Live telemetry versus forensic artefacts.** Telemetry is a stream of timestamped records produced by logging configuration; it can be absent or cleared. Artefacts are state left on disk or in memory; they are collected afterwards, may have coarse or no timestamps, and are harder to tamper with completely.

| Artefact | What it proves | Survives log clearing | Analysis | Tier |
| --- | --- | --- | --- | --- |
| Windows event log files | Records of activity, plus whether logs were cleared (1102, 104) and record-number gaps | No (that is the point) | Parse, check sequence continuity | Core |
| Registry persistence keys (Run keys, services, scheduled tasks) | Configured persistence and its target path | Yes | Registry parser; compare with baseline | Recommended |
| Prefetch | A program ran, how many times, and recent run times | Yes | Prefetch parser | Recommended |
| Amcache and Shimcache | A program existed or executed, with hash or path | Yes | Registry-based parsers | Recommended |
| NTFS MFT and USN journal | A file was created, renamed or deleted, with timestamps | Yes | MFT and journal parsers | Recommended |
| Scheduled task XML and service configuration | Exact persistence definition | Yes | File parse | Recommended |
| SRUM | Application and network usage over time | Yes | ESE database parser | Optional |
| WMI repository | WMI-based persistence | Yes | Repository parser | Optional |
| Memory image | Running processes, injected code, network state, loaded credentials-related activity | Yes | Volatility 3 (section 17) | Optional (advanced) |

Artefacts with little investigative value in this scope are excluded: browser history, shell bags, jump lists and documents.

**Collection.** In the lab, acquisition is exact: shut down or snapshot the VM and take the disk image, plus a memory image if the scenario needs one. Collection scripts copy artefacts into the evidence vault and record SHA-256 hashes in a manifest.

**Storage and integrity**

- Layout: `evidence/<run-id>/<host>/<artefact-type>/` with a manifest and a chain-of-custody log (who or what collected it, when, how).
- The vault is read-only to analysis code. Parsers work on copies.
- Every derived record keeps the artefact hash and the location inside it.

**Linking evidence to findings.** Each parsed artefact becomes an evidence record: type, source artefact, key or path, values, timestamps, hash, and the finding IDs it relates to with a relation of *confirms*, *contradicts* or *context*. A service-install finding is confirmed by the registry service key and by the file written to disk at the matching time; a missing artefact is recorded as a gap, not silence.

**Contribution to reconstruction.** Artefacts supply the facts logs often lack: that a binary actually ran (Prefetch, Amcache), that persistence really exists (registry, task XML), when a file arrived (MFT), and that logs were tampered with. They raise confidence and let reconstruction continue after a log-clearing step.

## 17. Memory forensics

**Decision: memory forensics is an advanced component, not part of the core.** The core must prove its value from logs and durable disk artefacts. Memory analysis adds acquisition steps, large files (a 4 GB image per host), matching symbol tables and slow runs, and it is the most likely piece to stall the project. It is built after the core is stable, as a bounded module with a fixed set of questions.

**What memory evidence is useful**

- Processes that logs missed, or were cleared before collection, including processes hidden from the normal process list.
- The command line and parent of a suspicious process at the time of capture.
- Network connections open at capture time.
- Code injected into otherwise legitimate processes.
- Installed services and loaded modules for a suspicious process.

**Acquisition.** In the lab the simplest route is to capture memory at the hypervisor level (a suspended or snapshotted VM saves its RAM) and convert it to a format the analysis tool reads. Capture happens at a defined moment in the scenario, recorded in ground truth, so findings can be compared with the memory state at that time.

**Analysis.** [Volatility 3](https://pypi.org/project/volatility3/) is driven from Python. The planned plugin set is deliberately small: process list and process scan (the difference reveals hidden processes), process tree, command lines, network scan, suspicious injected-memory regions, services and registry hive listing. Windows symbol tables for the exact guest build must be staged ahead of time so analysis works offline.

**Normalisation.** Plugin output is converted into the same evidence-record format used for disk artefacts: host, artefact type, process name, PID, create time, command line, path, connection details, and the image hash.

**Linking to findings.** A memory process is matched to a finding by host, image path and create time. PID alone is never used, because PIDs are reused. Matches are recorded as *confirms*, *contradicts* or *context*; a process present in memory but absent from telemetry becomes a new finding of its own, marked as memory-only.

**Contribution to reconstruction.** Memory confirms that an action really happened, fills gaps where logging failed, and exposes activity that never reached the logs. It raises confidence on credential-access and injection steps in particular.

**Limits.** Memory shows one moment, not a history. Results depend on the guest build and symbols, and a plugin that fails on one Windows build must be reported, not silently skipped.

## 18. Unified timeline

The timeline merges telemetry, forensic artefacts and memory evidence into one ordered list of things that happened, each saying where it came from and how much to trust it. It is built after correlation, so it carries the sequence each entry belongs to.

**Timeline event structure**

```json
{
  "timeline_id": "tl-0007",
  "run_id": "run-2026-10-05-a",
  "ts_utc": "2026-10-05T10:05:41.212Z",
  "ts_precision": "ms",
  "ts_original": "2026-10-05 14:05:41.212 +04:00",
  "host": "SRV01",
  "actor": {"user": "CORP\\carol", "logon_id": "0x3e7a1", "process_guid": null},
  "action": "Network logon from WS01 (10.10.10.21)",
  "kind": "telemetry",
  "sources": [{"type": "evtx", "file": "SRV01/Security.evtx", "record": 48211, "event_id": 4624}],
  "finding_ids": ["f-0003"],
  "technique": "T1021.002",
  "confidence": "high",
  "sequence_id": "seq-01",
  "stage": 2
}
```

**Timestamp normalisation.** All times are converted to UTC and stored with their original value and a precision label (`ms`, `s`, `min`, or `unknown`). Artefact times with coarse precision (for example a last-run time) are shown as a range, not as an exact moment. A per-host clock offset, measured against DC01 in the lab, is applied and recorded; a warning appears when offsets exceed one second.

**Ordering.** Sort by corrected UTC time, then by causal tie-breaks: parent before child, source-host connection before target-host logon. Entries with unknown precision are placed in their range and flagged. The timeline never invents precision it does not have.

**Deduplication.** The same fact seen by several sources becomes one entry with several source references. Process creation seen in Sysmon 1 and Security 4688 is one entry, and confidence rises because two independent records agree.

**Confidence.** *High*: two or more independent sources, or a source plus a forensic artefact. *Medium*: one reliable source. *Low*: inferred or single weak source. The basis is stored with the entry.

**Grouping.** Entries group by process, by logon session and by sequence. Within a sequence they are assigned to ATT&CK tactic stages in the order observed, using the technique and tactic from the pinned ATT&CK version.

**Navigation: finding → evidence → timeline event → attack sequence.** Every timeline entry holds the IDs of its findings and source records; every finding links to its sequence; every sequence lists its entries in order. An analyst can move in any direction without searching.

**Example reconstructed timeline (running example, lab only)**

| Time (UTC) | Host | What happened | Sources | Stage | Confidence |
| --- | --- | --- | --- | --- | --- |
| 10:02:11 | WS01 | Non-system process reads credential-store memory as alice | Sysmon 10; memory image | Credential access (T1003.001) | High |
| 10:05:40 | WS01 | Same process tree connects to SRV01 on the SMB port | Sysmon 3 | Lateral movement | Medium |
| 10:05:41 | SRV01 | Network logon for carol from WS01 | Security 4624 | Lateral movement (T1021.002) | High |
| 10:05:48 | SRV01 | New service installed and started | System 7045; registry service key; Prefetch | Persistence or execution (T1543.003) | High |
| 10:09:30 | SRV01 | Security log cleared | Security 1102 | Log clearing (T1070.001; tactic taken from ATT&CK v19 data) | High |
| 10:09:31 onward | SRV01 | No Security events recorded until the next boot | Record-number gap | Supports the log-clearing step | Medium |

## 19. Incident model

**Definition.** An incident is a bounded set of related findings, grouped as one or more attack sequences, that together warrant analyst attention as a single story: a defined time range, a set of hosts and users, and an ordered chain of attacker steps.

**When findings become an incident.** A sequence is opened as an incident when any of these holds:

1. It has at least two distinct ATT&CK stages joined by links of medium strength or better.
2. It contains a high-severity finding of high confidence.
3. It contains a corroborated finding on a domain controller.

Two sequences merge into one incident when they share a strong link (the same logon session, process lineage or matched network connection). Single low-confidence findings stay in a triage queue and do not open incidents on their own.

**Fields.** The set below is derived from what an analyst needs to decide, verify and hand over; fields that only decorate were left out.

| Field | Purpose |
| --- | --- |
| `incident_id`, `run_id` | Stable identity and the data run that produced it |
| `title` | Auto-generated from stages and hosts, for example "Credential theft on WS01 followed by lateral movement to SRV01"; editable |
| `status` | `new`, `triaged`, `investigating`, `confirmed`, `false_positive`, `closed` |
| `severity`, `confidence` | Impact if true; likelihood it is real, with the basis for each |
| `time_start`, `time_end` | Bounds from the first and last timeline entry |
| `hosts`, `users` | Affected entities with their roles |
| `sequence_ids`, `finding_ids`, `evidence_ids` | The structure behind the story |
| `techniques` | ATT&CK techniques with tactic, pinned ATT&CK version |
| `stages` | Ordered stage summary used for the report's kill-chain view |
| `link_reasons` | Why findings were joined, so the story can be challenged |
| `gaps` | Unattached findings, missing artefacts, parse-coverage warnings |
| `analyst_notes`, `conclusion` | Human judgement kept separate from machine output |
| `provenance` | Pipeline version, configuration hash, rule-set version |

**Lab-only field kept apart.** `ground_truth_match` (which scripted attack this incident corresponds to) lives in the evaluation output, not in the incident record the analyst sees. Detection and correlation code can never read ground truth, which prevents the evaluation from being contaminated.

**Lifecycle.** An incident starts as `new`, moves to `triaged` when an analyst accepts it, to `investigating` during evidence review, and ends as `confirmed` or `false_positive`, then `closed`. Every status change is logged with who and when.

## 20. MITRE ATT&CK integration

ATT&CK is used as a shared vocabulary and as a measurement frame. It is never used as a source of detections or as proof of an attack by itself.

**What is mapped, and when**

- **Rules and hunts** carry a technique ID when they are written, and the mapping is reviewed with the rule.
- **Findings** inherit the technique; the finding links to the exact events that justify the claim.
- **Evidence records** inherit techniques from the findings they confirm.
- **Sequences and incidents** aggregate techniques and check tactic order for plausibility, never to create links.
- **Scenarios** (attack emulation) carry the *expected* technique, which is how coverage is measured.

**Version pinning.** Every run records the ATT&CK version. [ATT&CK v19](https://attack.mitre.org/resources/updates/updates-april-2026/) (28 April 2026) split Defense Evasion into two tactics, Stealth and Defense Impairment, so tactic names and groupings in older rules and reports change between versions. TraceHound reads technique and tactic data from the official STIX release rather than hard-coding them. ATT&CK v18 added [detection strategies and analytics](https://medium.com/mitre-attack/attack-v18-8f82d839ee9e) to technique pages, which are useful as design input for hunts but are not copied as rules.

**Tactics.** A tactic is stored as the goal of a step in a sequence (credential access, lateral movement, and so on). Techniques with more than one tactic are assigned to the tactic that matches the observed behaviour in context, with the choice recorded.

**How ATT&CK helps.** Investigation: it gives analysts a common language and a plausibility check on attack order. Reporting: it drives the kill-chain view and the coverage heatmap.

**Tagged versus measured coverage**

> "Our detections are tagged with ATT&CK" means a rule claims a technique. It says nothing about whether the rule fires on the real activity.

> "We measured actual ATT&CK detection coverage" means the technique was executed in the lab and TraceHound produced a true-positive finding for it.

TraceHound reports four separate numbers, never merged into one:

```math
\text{Tag coverage} = \frac{|\{t \in S : \text{a rule is tagged } t\}|}{|S|}

\text{Test coverage} = \frac{|\{t \in S : t \text{ was emulated}\}|}{|S|}

\text{Detection coverage} = \frac{|\{t : \text{emulated and detected (true positive)}\}|}{|\{t : \text{emulated}\}|}

\text{Robust detection}(t) = \frac{\text{variants of } t \text{ detected}}{\text{variants of } t \text{ run}}
```

`S` is the in-scope technique set: Enterprise techniques in the pinned ATT&CK version that apply to Windows and whose required telemetry exists in the lab. Each technique is shown on the heatmap in one of five states: *not tested*, *tested and missed*, *detected in one variant*, *detected in most variants*, *detected with corroborating evidence*.

**Limits stated in every report.** Detecting one procedure is not coverage of the whole technique; a technique with many procedures needs several variants to claim coverage. A heatmap shows what was tested in this lab, not security in general.

## 21. Attack emulation

Attack emulation exists to produce evidence with known truth, not to demonstrate attacks. Every scenario runs only inside the isolated lab of section 9, from a restored snapshot, using published emulation frameworks (Atomic Red Team for single techniques, Caldera for chains). This document specifies methodology, not exploit steps.

**Scenario design.** One scenario is one file that states an objective, the techniques it exercises, an ordered list of steps (each pointing to an Atomic test or a Caldera ability by identifier), prerequisites, cleanup, and, before the run, the expected evidence and expected detections. Writing the expectation first prevents the evaluation from being shaped by the result.

```yaml
scenario: S1-cred-access-to-lateral
objective: Credential access on a workstation followed by lateral movement to a server
attck_version: v19
steps:
  - id: step-1
    technique: T1003.001
    runner: atomic
    ref: "<atomic test id>"
    host: WS01
    expected_evidence: [sysmon-10]
    expected_detection: true
  - id: step-2
    technique: T1021.002
    runner: caldera
    ref: "<ability id>"
    host: WS01 -> SRV01
    expected_evidence: [sysmon-3, security-4624]
    expected_detection: true
variants: [default, renamed-binary, alternate-parameters]
cleanup: restore-snapshot
```

**Initial scenario catalogue**

| Scenario | Purpose |
| --- | --- |
| S1 Credential access then lateral movement | Core correlation test across two hosts |
| S2 Persistence by service and scheduled task | Persistence detection and forensic confirmation |
| S3 Kerberos ticket abuse | Authentication-based detection on the DC |
| S4 Log clearing and defence impairment | Detection when evidence is destroyed; forensic fallback |
| S5 Living-off-the-land execution chain | Behavioural hunts rather than rule matches |
| S6 Benign twin | Legitimate administrator actions that resemble attacks, to measure false positives |

**Execution procedure (identical every run)**

1. Restore the baseline snapshot of every VM.
2. Pre-run checks: required logging enabled, clocks within one second, log channels empty.
3. Start the ground-truth recorder and write the scenario header.
4. Run each step; the runner records start time, end time, host, user, command identifier and exit status.
5. Capture memory at the scenario's defined moment, if configured.
6. Run the cleanup defined in the scenario, then collect logs and artefacts with the collector.
7. Post-run check: the expected evidence exists. Missing expected evidence means the run is marked *invalid*, not *missed*.

**Repeatability.** Tool versions and the scenario file are pinned and hashed into the run ID. Each scenario runs at least five times, so timing variance and flaky steps are visible. Variants of the same technique (default, renamed binary, changed parameters) are separate runs of the same scenario.

**Comparing expected with actual.** The evaluator reads the scenario's expected evidence and detections, plus the recorded ground truth, and compares them with TraceHound's output (section 22).

## 22. Ground-truth system

Ground truth is the recorded account of what actually happened during a run, written by the attack runner, not reconstructed afterwards. It is stored separately from telemetry and is never readable by detection or correlation code.

**Record per step**

```json
{
  "run_id": "run-2026-10-05-a",
  "scenario": "S1-cred-access-to-lateral",
  "variant": "default",
  "step_id": "step-2",
  "attack_id": "S1/step-2",
  "technique": "T1021.002",
  "host": "WS01",
  "target_host": "SRV01",
  "user": "CORP\\carol",
  "start_utc": "2026-10-05T10:05:38.900Z",
  "end_utc": "2026-10-05T10:05:49.400Z",
  "activity": "caldera ability <id>",
  "exit_status": "success",
  "expected_evidence": ["sysmon-3", "security-4624"],
  "expected_detection": true,
  "validity": "valid",
  "kind": "attack"
}
```

Benign actions (scenario S6 and background activity) use the same record with `kind: "benign"`, so false positives can be scored as precisely as true positives.

**Validity.** A step is *valid* only if the runner reports success and the post-run check finds its expected evidence. A step that did not run, or left no evidence, is marked *invalid* and excluded from detection-rate denominators, because a missed detection of nothing is not a miss.

**Matching rules (finding to ground truth)**

| Outcome | Condition |
| --- | --- |
| True positive | Finding is on the step's host (or target host), its technique matches the step's technique or a documented equivalent, and its referenced events fall within the step window plus a tolerance (default 5 seconds) |
| False negative | A valid step with `expected_detection: true` has no matching finding |
| False positive | A finding that matches a benign record, or that matches no record while the run is fully described by ground truth |
| Unexplained | A finding with no match during a run where activity is not fully described (for example background noise). It is adjudicated once by hand, and the decision is stored as a label so the score is reproducible |

**Time to detect.** Computed on event time: the timestamp of the first matching event the finding cites, minus the step start. Processing latency (how long TraceHound took to run) is reported separately, so batch analysis is not confused with real-time capability.

**Incident-level comparison.** An incident corresponds to a scenario run when most of its findings match that run's steps. The evaluator then measures step coverage (valid steps present in the incident), purity (incident findings that belong to the attack), link accuracy (correct step-to-step links) and ordering accuracy.

**Integrity.** The ground-truth file is hashed with the run, written before analysis starts, and stored in a directory that the analysis process cannot read. This separation keeps the evaluation honest.

## 23. Evaluation framework

Evaluation answers one question: given known attacks and known benign activity, how well does TraceHound detect, link, explain and reconstruct, and how reliable is that answer? Unit of analysis matters, so each metric names what it counts: **steps** (a scripted attack action), **findings** (one claim from a rule or hunt), or **incidents**.

```math
\text{Precision} = \frac{TP}{TP + FP} \qquad \text{Recall (detection rate)} = \frac{TP}{TP + FN}

F_1 = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}

\text{False-positive rate} = \frac{\text{false-positive findings}}{\text{host-hours of benign activity}}

\text{Detection latency} = t_{\text{first matching event}} - t_{\text{step start}}

\text{Link precision} = \frac{\text{correct links}}{\text{links made}} \qquad \text{Link recall} = \frac{\text{correct links}}{\text{true step-to-step links}}

\text{Step coverage} = \frac{\text{valid steps present in the incident}}{\text{valid steps in the scenario}}

\text{Evidence completeness} = \frac{\text{expected evidence items found}}{\text{expected evidence items}}
```

True negatives are not reported, because the number of "things that were correctly not flagged" depends on how events are counted and can be made arbitrarily large. The false-positive rate is therefore expressed per host-hour of benign activity.

| Metric | Meaningful when | Misleading when |
| --- | --- | --- |
| Detection rate (recall), per step | Steps are valid and ground truth is exact | Scenarios are the ones the rules were written for |
| Precision | A realistic benign baseline exists | The benign baseline is a few minutes of idle lab activity |
| F1 | Comparing versions of TraceHound on the same data | Compared across different datasets |
| False-positive rate per host-hour | Benign runs are long and varied | Benign runs are short; the rate is understated |
| Detection latency | Reported as median and 90th percentile with event time | Mixed with processing time |
| Investigation effort | Measured as findings reviewed before and after correlation, and time to a complete incident | Used as a claim about real analyst time without a user study |
| Reconstruction accuracy | Link precision, link recall and ordering accuracy (rank correlation of reconstructed against true order) are all reported | Only step coverage is reported |
| Evidence completeness | Expected evidence is defined before the run | Expected evidence is defined after seeing the output |
| ATT&CK coverage | The four numbers in section 20 are shown separately | Collapsed into one percentage |
| Processing performance | Events per second, peak memory and time per GB of EVTX are measured on stated hardware | Measured on a tiny dataset |

**Controlled experiments**

1. **Baseline detection:** each scenario run at least five times; report step-level recall and latency with the spread.
2. **Variation robustness:** the same techniques with renamed binaries and changed parameters; report the drop in recall per variant.
3. **False-positive baseline:** the benign twin scenario plus long background runs of ordinary activity; report false positives per host-hour per rule.
4. **Telemetry ablation:** repeat runs with a source disabled (no Sysmon, no PowerShell logging, logs cleared) to show which evidence each detection depends on.
5. **Correlation ablation:** compare analyst workload with findings only against incidents (findings reviewed per attack).
6. **Forensic contribution:** compare reconstruction and confidence with and without artefacts, especially in the log-clearing scenario.
7. **Scale test:** replay a dataset many times larger than a lab run to measure how processing time grows.

**Statistics.** With only a handful of runs per scenario, proportions are reported with a Wilson confidence interval and the raw counts, not as bare percentages.

**Main sources of misleading results.** (1) The author writes both the attacks and the detections, so rules overfit; mitigate by freezing the rule set before a hold-out scenario is run and by checking against public attack log samples that the author did not generate. (2) A quiet lab understates false positives. (3) Invalid steps excluded from denominators can flatter recall if the exclusion rule is too loose; report the number excluded. (4) Matching tolerances can be tuned to improve scores; fix them before running.

## 24. Comparative evaluation

Comparison is appropriate and useful, but only against baselines that read the same data. TraceHound is compared with simpler versions of itself first, then with open-source tools that analyse the same exported logs.

| Baseline | What it is | Fair to compare on | Not fair to compare on |
| --- | --- | --- | --- |
| Rules only (TraceHound layer 1) | Unmodified community Sigma rules, no hunts, no correlation | Step recall, false positives, latency | n/a (this is an ablation of TraceHound itself) |
| Rules + behavioural hunts | Layers 1 and 2, no correlation | Step recall on variants | Incident-level metrics (it makes no incidents) |
| Full TraceHound | All layers | Everything | n/a |
| [Hayabusa](https://github.com/Yamato-Security/hayabusa) | Sigma-based hunting and timeline generation for Windows event logs | Step recall, false positives, parse and run time on the same EVTX | Incident reconstruction and forensic linking, since it produces detections and timelines |
| [Chainsaw](https://github.com/WithSecureLabs/chainsaw) | Rapid hunting over EVTX and some forensic artefacts, with Sigma support | Same as above | Same as above |
| Public attack log samples | Third-party EVTX datasets of known attacks | Sanity check that rules generalise beyond the author's own scenarios | Scoring correlation, if ground truth for linking is not published |

Each tool was confirmed on its project page to read Windows event logs and support Sigma rules; verify versions and options when running them.

**Fair protocol**

1. **Same input:** identical evidence bundles and the same ground truth for every tool.
2. **Two configurations:** *out of the box* (each tool's own default rules) to measure the product experience, and *equalised rules* (the same Sigma subset loaded into each tool) to separate engine behaviour from rule-set differences. Report both.
3. **Pinned versions** of every tool, recorded in the report.
4. **No post-hoc tuning:** either every tool gets the same tuning effort, or none does.
5. **Same scoring:** one matching procedure from section 22 applied to every tool's output, converted to the finding format.

**What is deliberately not compared**

- Enterprise EDR or SIEM products. They use kernel-level sensors, vendor threat intelligence and cloud analytics, so telemetry access differs fundamentally and any score would mislead.
- Live-endpoint platforms such as [Velociraptor](https://github.com/velocidex/velociraptor/releases) on detection rate, because they collect different data from running endpoints. It is discussed qualitatively in section 28.
- Speed against compiled tools on tiny datasets. Report performance as a trend with data size, not a race.

**Expected outcome, stated in advance.** Hayabusa and Chainsaw should match or beat TraceHound on raw rule-based detection speed and breadth. TraceHound's claim is narrower: lower analyst workload through correlation, evidence-linked reconstruction, and measured link accuracy. The comparison tests that narrower claim, and it is acceptable if the results are mixed.

## 25. User experience

The interface is designed around **investigation**: every screen answers a question an analyst has at that moment, and every claim on screen is one click from its evidence. It is deliberately small, six screens plus a lab-mode screen, because a dashboard that is not wired to evidence is decoration.

| Screen | Question it answers | Key elements |
| --- | --- | --- |
| Incident queue (first screen) | What needs attention first? | One row per incident: story title, severity, confidence, time range, hosts. Unattached findings in a separate tab so nothing is hidden |
| Incident overview | What happened, in one minute? | Summary sentence, stage strip (credential access, lateral movement, and so on), affected hosts and users, confidence with its basis, gaps and warnings |
| Timeline | In what order, and from where? | Entries grouped by host and stage; filters by host, user, source; each entry expands to the source events or artefact; links between steps show their reason |
| Evidence panel | Is this claim true? | Raw event fields, artefact view, hashes, and for each item *confirms*, *contradicts* or *context* |
| Entity pivot | What else did this host, user or process do? | All findings and timeline entries for that entity across runs |
| Report and decision | What do we conclude and hand over? | Status, notes, conclusion, ATT&CK techniques, export to HTML, PDF and JSON |
| Lab mode (evaluation only) | How well did TraceHound do on this run? | Scorecard, ATT&CK coverage heatmap, ground-truth overlay on the timeline, missed steps and false positives. Hidden in analyst mode |

**Investigation workflow**

1. **Triage.** Open the queue; incidents are ordered by severity then confidence. Findings that did not join an incident are reviewed separately in bulk.
2. **Open an incident.** Read the summary sentence and stage strip to decide if it is plausible.
3. **Verify the key steps.** Click each stage entry to see source events or artefacts; mark each as confirmed, rejected or uncertain.
4. **Challenge the links.** Open the link reasons between steps. A link the analyst rejects can be cut, and the incident splits into two with the change recorded.
5. **Check the gaps.** Read what is missing: absent artefacts, parse-coverage warnings, unattached findings on the same hosts.
6. **Conclude.** Set status, write the conclusion and add notes; these stay separate from machine output.
7. **Report.** Export the incident report. In lab mode, export the evaluation report for the run.

**ATT&CK in the interface.** Inside an incident, techniques are shown per step with the evidence that supports each. The coverage heatmap lives in lab mode, not in the analyst's triage path.

**Design rules.** No panel that cannot name its data source. Machine conclusions and human conclusions are visually distinct. Confidence is shown with its basis, never as a bare score. The core system must remain usable from the command line and exported reports if the interface is not built.

## 26. Reporting

TraceHound produces two reports. The **incident report** lets someone who was not in the investigation understand and challenge it. The **evaluation report** states how well the system performed and how far that result can be trusted. Both are generated from stored records by templates, so they can be rebuilt exactly.

**Incident report structure**

| # | Section | What it contains | Question it answers |
| --- | --- | --- | --- |
| 1 | Header | Incident ID, title, run or environment, ATT&CK version, pipeline version and configuration hash | Can this be reproduced? |
| 2 | Summary | Five lines: what happened, severity, confidence, affected assets, status | What do I need to know in a minute? |
| 3 | Scope | Hosts, users, time range, data sources used and parse coverage | How wide is this, and how complete is the data? |
| 4 | Attack narrative | The kill-chain view: one paragraph per stage with time, technique and evidence references | What did the attacker do, and in what order? |
| 5 | Timeline | The unified timeline table with sources and confidence per entry | Exactly when and where? |
| 6 | Evidence index | Each item: ID, source, hash, relation to a finding (confirms, contradicts, context) | What supports each statement? |
| 7 | ATT&CK mapping | Technique, tactic, step and the evidence behind it | Which techniques were involved? |
| 8 | Confidence assessment | Why the confidence is what it is, link reasons, alternative explanations considered, gaps and limits | How sure are we, and what could be wrong? |
| 9 | Detection effectiveness (lab mode) | Which steps were detected, time to detect, steps missed, false positives, comparison with ground truth | How well did the system do on this attack? |
| 10 | Suggested follow-up | Containment and hardening actions proposed for analyst approval; detection improvements for missed steps | What next? |
| 11 | Appendix | Method summary, reproduction command, glossary | How do I rerun this? |

**Evaluation report structure.** Scope and versions; scenarios and run counts; headline numbers with confidence intervals (section 23); ATT&CK coverage in the four forms (section 20); false-positive baseline; ablation results (rules only, behavioural, correlated, with and without artefacts); comparison with baseline tools under the fair protocol (section 24); stated limitations.

**Formats.** HTML as the primary output (searchable, linkable to evidence), PDF for sharing, JSON for machines. Every statement in the narrative carries an evidence reference, and a report cannot be generated with an unreferenced claim.

## 27. Optional AI / LLM component

**Verdict: an LLM adds modest value in two narrow places and none in the core.** Detection, correlation and scoring must stay deterministic and testable; a language model would make them harder to evaluate without making them more accurate. It is therefore an experimental, off-by-default feature, built last, and the project is complete without it.

**Where it can help**

- Writing a plain-language summary of an incident from the structured incident record.
- Explaining an unfamiliar event or command to a junior analyst.
- Suggesting next hunts or artefacts to check, as questions for the analyst to decide on.

**Where it must not be used:** deciding whether something is malicious, creating links between findings, setting severity or confidence, or computing any evaluation metric.

**Evidence access and citation.** The model receives only the structured incident record: findings, evidence records and timeline entries, each with an ID. Every sentence it produces must cite those IDs. A validator checks that each cited ID exists in the incident and that numbers, hosts and times quoted match the record; sentences that fail are removed and the failure is logged.

**Hallucination controls**

- Output is limited to claims supported by cited records; free-form speculation is disallowed by the prompt and enforced by the validator.
- The summary is labelled as AI-generated and is always shown beside the evidence it cites.
- Quality is measured, not assumed: an *unsupported-claim rate* is computed on a fixed set of incidents where the correct summary is known.

**Prompt injection is the main security risk.** Logs contain attacker-controlled text: command lines, file names, script content, host names. That text can contain instructions aimed at the model. Defences: attacker-controlled strings are passed as quoted data in a separate, clearly delimited field and never concatenated into instructions; the model has no tools, no network access and no ability to write to the store; its output is rendered as plain text; and a fixed set of injection test cases (logs containing instructions) must pass before release.

**Deployment.** Run a local open-weight model or an API model on synthetic lab data only. If real data were ever used, privacy and data-residency requirements would need a separate review.

**Analyst trust.** The feature is switchable per incident, shows its citations, and never overwrites human conclusions.

**Honest assessment.** For a hiring manager, a well-evaluated deterministic pipeline is more impressive than an AI feature. Include the copilot only if the core, evaluation and documentation are finished.

## 28. Existing tools and competitors

Much of what TraceHound does already exists in mature open-source tools. The table separates what was confirmed on project pages this week from what comes from general knowledge and should be re-checked before it is quoted.

| Tool | What it already provides | Overlap with TraceHound |
| --- | --- | --- |
| [Hayabusa](https://github.com/Yamato-Security/hayabusa) (confirmed) | Sigma-based threat hunting and fast forensic timelines from Windows event logs; CSV, JSON and JSONL output; claims full Sigma support including version 2 correlation rules | Rule-based EVTX detection, ATT&CK-tagged findings and timelines |
| [Chainsaw](https://github.com/WithSecureLabs/chainsaw) (confirmed) | Fast hunting over event logs, the MFT, registry hives, Shimcache, SRUM, Amcache and ESE databases, with Sigma rules | Rule-based hunting plus several forensic artefacts |
| [Velociraptor](https://github.com/velocidex/velociraptor/releases) (confirmed; 0.77.1, 23 Jun 2026) with a [published detection-and-forensics methodology](https://arxiv.org/html/2606.28812) | Endpoint collection and hunting; the paper describes four stages: durable-artefact baselines, Sigma rules correlated with corroborating artefacts, attack-chain reconstruction by sequencing detections, and ATT&CK and confidence labels | The closest conceptual overlap: evidence-backed detections and chain reconstruction |
| [Timesketch](https://github.com/google/timesketch) and [Plaso](https://github.com/log2timeline/plaso) (confirmed) | Collaborative forensic timeline analysis with annotations and tags; Plaso builds super-timelines | The timeline and analyst annotation parts |
| Wazuh, Security Onion, Elastic Security, Splunk, Microsoft Sentinel (general knowledge) | Collection at scale, alerting, correlation rules, dashboards | Alert correlation and case views |
| Splunk Attack Range and VECTR (general knowledge) | Lab build with emulation and log collection; tracking purple-team test outcomes against ATT&CK | Lab, emulation and per-technique outcome tracking |
| BloodHound (general knowledge) | Active Directory attack-path analysis | Different problem; complementary |
| Atomic Red Team and Caldera (confirmed to exist; used as dependencies) | Attack emulation | Used, not competed with |

**What TraceHound would reproduce.** Sigma-based detection over exported event logs, ATT&CK tagging, timeline generation, and the general idea of attack-chain reconstruction.

**What it should not claim as unique.** Sigma hunting on EVTX (Hayabusa, Chainsaw), forensic timelines (Timesketch, Plaso), evidence-backed detection and chain reconstruction as ideas (the Velociraptor methodology), and purple-team outcome tracking.

**What it can legitimately do differently**

- Treat **ground truth as a first-class input**, so that detection, link accuracy and reconstruction accuracy are measured per run, not asserted.
- Report **link-level accuracy**: not only "was a step detected" but "was the connection between steps correct", with stated reasons for every link.
- Store forensic artefacts as *confirms*, *contradicts* or *context* evidence attached to findings, with explicit gaps.
- Package the whole lab, scenarios and scoring as a **reproducible experiment** that someone else can rebuild.

These are narrower than "a new threat hunting platform", and they are defensible.

## 29. Novelty and research contribution

No single feature of TraceHound is new. The defensible contribution is **measured, evidence-linked attack reconstruction**: a reproducible way to show not just that steps were detected, but that they were linked correctly and supported by evidence.

| Area | Status | Defensible? | How to defend it |
| --- | --- | --- | --- |
| Integration of existing tools | Common | No, as a headline | Engineering value only |
| Reproducibility | Often claimed, rarely packaged | Yes, if delivered | Lab as code, pinned versions, one command to rebuild and rerun every experiment |
| Attack reconstruction | Done by commercial products and by the Velociraptor methodology | Only as measured reconstruction | Report link precision, link recall and ordering accuracy against scripted ground truth |
| Forensic correlation | Partly done (Velociraptor, Chainsaw artefacts) | Narrowly | The *confirms / contradicts / context* evidence model and explicit gap reporting, tested with and without artefacts under log clearing |
| Quantitative evaluation | Rare in student and portfolio projects | **Yes, the strongest** | Four coverage numbers (section 20), confidence intervals, benign baselines, hold-out scenarios |
| Detection comparison | Possible against Hayabusa and Chainsaw | Yes, under the fair protocol | Equalised-rule and out-of-the-box comparisons, results reported even if unfavourable |
| Investigation methodology | Analyst workflow ideas are common | Weakly | A small user study with a few analysts would be needed; otherwise do not claim it |
| Evidence-driven analysis | Core principle of DFIR | Not novel | A design principle, not a contribution |

**Testable thesis.** *Correlating findings by authentication, network and process links, and attaching forensic evidence to each link, reduces the number of items an analyst must review while keeping step-level recall, and reconstructs attack order with measurable accuracy, in a reproducible Windows Active Directory lab.* The experiments in section 23 can support or refute it. A negative or mixed result is still a valid, honest finding.

**Possible secondary contribution.** A released dataset of lab runs: logs, artefacts and ground truth labelled at step and link level. Public attack log samples exist, but whether any provides cross-host link labels should be confirmed with a literature search before the dataset is described as novel.

**Before any novelty claim.** Do a short literature and tool search, record the sources, and phrase the claim as "a reproducible evaluation of ..." rather than "the first ...".

## 30. Software architecture

TraceHound is a pipeline of small modules that exchange typed records through files. Each module can be run, tested and replaced on its own, and the same code runs from the command line, the API and the tests.

| Layer | Responsibility | Notes |
| --- | --- | --- |
| Backend (Python package) | All ingestion, detection, correlation, forensics, timeline, incident and evaluation logic | Typed with Pydantic models; pure functions where possible; no global state |
| Data layer | Parquet files for events and records; DuckDB for queries; a read-only evidence vault on disk | Schema version in every file |
| Detection layer | Sigma rule compilation to SQL; hunt plug-ins | A hunt is a class with an ID, hypothesis, technique, query and benign-explanation list |
| Behavioural analysis | Hunt library plus baseline builder | Baselines built from clean runs only |
| Correlation | Link proposers, link scorer, sequence builder | Link rules are data (configuration), not scattered code |
| Forensics | Registry, disk-artefact and memory adapters returning evidence records | Each adapter reports coverage and failures |
| Timeline and incidents | Timeline builder, incident manager, status log | Deterministic given the same inputs |
| Reporting | Jinja2 templates, HTML and PDF builders | Reports are generated, never hand-edited |
| API | FastAPI over incidents, findings, evidence and evaluation results | Read-mostly; only analyst status and notes are writable |
| Frontend | React with TypeScript, six screens plus lab mode | Reads only from the API |
| Configuration | One versioned YAML configuration, hashed into every run | Includes thresholds, windows and rule selections |
| Testing | pytest with fixtures, golden-file tests, attack-replay tests | Section 36 |

**Repository structure**

```text
tracehound/
  README.md
  pyproject.toml
  Makefile                  # make lab, make run, make eval, make test, make report
  docs/
    architecture.md  methodology.md  evaluation.md  lab-guide.md
    schemas/                # event, finding, evidence, incident, ground-truth schemas
    adr/                    # architecture decision records
  lab/
    packer/  ansible/       # lab as code
    gpo/                    # audit and PowerShell logging policy
    sysmon/                 # pinned Sysmon configuration
  scenarios/                # S1-S6 scenario files and variants
  rules/
    sigma/                  # pinned subset of community rules + version file
    custom/                 # own rules
  src/tracehound/
    cli.py  config.py
    models/                 # Pydantic schemas
    ingest/  normalise/  store/
    detect/  hunts/
    correlate/  forensics/  timeline/  incidents/
    attack/                 # ATT&CK data loader and coverage
    groundtruth/  emulation/  evaluate/
    report/templates/
    api/
    llm/                    # optional, off by default
  ui/                       # React frontend
  tests/
    unit/  integration/  e2e/  regression/  fixtures/
  datasets/                 # manifests and download scripts only, never raw evidence
  .github/workflows/ci.yml
```

**Rules of the codebase.** Raw evidence is never committed. Every external tool version is pinned. A change that alters scores requires the evaluation to be re-run and the result recorded. Decisions that shape the design are written as short architecture decision records in `docs/adr/`.

## 31. Data model

Every record carries `run_id` and `schema_version`. Records refer to each other by ID, so any object can be traced to the raw event it came from.

| Object | Purpose | Key fields |
| --- | --- | --- |
| Raw event | The parsed source record, unmodified | source file, record number, channel, event ID, original XML or JSON, file hash |
| Normalised event | One observed fact in the common schema | `event_id`, `ts_utc`, `host`, `user`, `process`, `logon`, `network`, `file`, `registry`, `raw_ref`, `source_event_id` |
| Detection definition | A rule or hunt | `detection_id`, `kind` (sigma or hunt), `hypothesis`, `technique`, `severity_hint`, `measured_precision`, `version` |
| Finding | One claim from a detection | `finding_id`, `detection_id`, `technique`, `severity`, `confidence`, `entities`, `event_ids`, `rationale`, `created_event_time` |
| Link | A proposed relationship between findings | `from`, `to`, `type`, `strength`, `reason` |
| Evidence | A forensic or telemetry item that supports or challenges a finding | `evidence_id`, `type`, `source_artifact`, `hash`, `values`, `finding_ids`, `relation` |
| Attack step (ground truth) | What really happened | Section 22 |
| Technique | An ATT&CK technique at the pinned version | `technique_id`, `tactics`, `name`, `attck_version` |
| Sequence | A connected set of findings in order | `sequence_id`, `finding_ids`, `link_ids`, `stage_order` |
| Incident | The unit of work | Section 19 |
| Timeline event | An ordered, attributed entry | Section 18 |
| Evaluation result | Scores for a run, scenario or experiment | `metric`, `unit`, `value`, `n`, `interval`, `config_hash` |
| Report | A generated document | `report_id`, `incident_id`, `format`, `content_hash`, `template_version` |

**Relationships.** A *raw event* produces one or more *normalised events*. Normalised events are *cited by* findings. Findings are joined by *links* into a *sequence*; sequences form an *incident*. *Evidence* attaches to findings with a relation. *Timeline events* are built from normalised events and evidence and carry finding and sequence IDs. *Attack steps* are matched to findings only inside *evaluation results*.

**Example: normalised event**

```json
{"event_id": "ev-9a31", "run_id": "run-2026-10-05-a", "schema_version": "1.0",
 "ts_utc": "2026-10-05T10:02:11.450Z", "host": "WS01",
 "event": {"source": "sysmon", "code": 10, "action": "process_access"},
 "user": {"name": "alice", "sid": "S-1-5-21-...-1104"},
 "process": {"guid": "{...}", "name": "proc.exe", "parent_guid": "{...}"},
 "target_process": {"name": "lsass.exe"}, "granted_access": "0x1010",
 "raw_ref": {"file": "WS01/Sysmon.evtx", "record": 20871}}
```

**Example: finding**

```json
{"finding_id": "f-0001", "detection_id": "hunt-cred-store-access", "technique": "T1003.001",
 "severity": "high", "confidence": "high",
 "entities": {"host": "WS01", "user": "alice", "process_guid": "{...}"},
 "event_ids": ["ev-9a31"], "evidence_ids": ["evd-0012"],
 "rationale": "Non-system process opened the credential store with read access; caller path is first-seen on this host."}
```

**Example: evidence record**

```json
{"evidence_id": "evd-0012", "type": "memory_process", "host": "WS01",
 "source_artifact": {"file": "WS01/memory.raw", "sha256": "..."},
 "values": {"process": "proc.exe", "pid": 4120, "create_time": "2026-10-05T10:01:58Z"},
 "finding_ids": ["f-0001"], "relation": "confirms"}
```

**Example: evaluation result**

```json
{"metric": "step_recall", "scenario": "S1", "variant": "default", "unit": "fraction",
 "value": 0.8, "n_valid_steps": 5, "interval_95": [0.38, 0.96], "config_hash": "..."}
```

The wide interval in the last example is intentional: with five valid steps, four detections cannot support a precise percentage.

## 32. Development roadmap

Phases follow the dependency order of section 7: contracts first, measurement before features, interface last. Phases 0 to 3 plus a minimal slice of 5 and 6 make the MVP (section 33). Phases 0 to 9 and 12 make the **Strong Portfolio Version**; phases 10 and 11 are the advanced version. Publish the repository after phase 7, then keep adding.

| Phase | Objective | Key tasks | Depends on | Deliverables | Tests | Definition of done |
| --- | --- | --- | --- | --- | --- | --- |
| 0. Foundations | Fix the contracts and repository | Repository, CI, event schema, finding and incident schemas, ground-truth format, ADR habit | None | Schemas in `docs/schemas/`, empty pipeline skeleton | Schema validation tests | Fixtures validate against every schema; CI is green |
| 1. Lab and telemetry | A rebuildable AD lab producing the required logs | Packer and Ansible scripts, domain, accounts, GPO logging, Sysmon config, snapshots, clock sync, collector | None (parallel to 0) | Lab-as-code, collector script, evidence bundle format | Lab health-check script | A scripted rebuild yields hosts whose logs contain every required event type |
| 2. Ingest and store | Turn bundles into queryable events | EVTX parsing, normaliser, Parquet and DuckDB store, parse-coverage report | 0, sample logs | `ingest` and `normalise` commands | Parser tests, golden files, coverage test | A lab bundle loads with parse coverage above 99% for required channels, and every drop is listed |
| 3. Detection and first evaluator | Rule-based findings and scoring | Sigma to SQL layer, rule selection, findings table, ground-truth recorder, scorer at finding level | 2, 1 | `detect` and `evaluate` commands | Rule-conversion tests, fixture detections, first scorecard | S1 and S2 scored; conversion failures listed |
| 4. Behavioural hunts | Variant-resistant detection | Hunt framework, baseline builder, 6 to 9 hunts, benign twin runs | 3 | Hunt library with hypotheses | Fixture sequences, variation runs, false-positive baseline | Every hunt has a stated hypothesis, a benign explanation list and a measured false-positive rate |
| 5. Correlation | Link findings into sequences | Link proposers, scorer, sequence builder, hub suppression | 3, 4 | `correlate` command | Link precision and recall on S1 to S5 | Link accuracy reported; unattached findings listed |
| 6. Timeline, incidents, reports | The story and the artefacts around it | Timeline builder, incident manager, HTML and PDF reports | 5 | Incident and evaluation reports | Golden-file report tests | An incident report builds from a run with every statement cited |
| 7. Full evaluation | Defensible numbers | All experiments in section 23, baselines against two open-source tools, ATT&CK coverage, hold-out scenarios | 3 to 6 | Evaluation report, heatmap | Repeat-run stability tests | Results reproduce from a clean rebuild with one command |
| 8. Forensic artefacts | Durable evidence | Evidence vault, registry and disk parsers, evidence linking, log-clearing scenario | 2, 6 | Evidence records and links | Parser fixtures, S4 scenario test | S4 reconstructs after log clearing with artefact evidence |
| 9. API and UI | Analyst-facing investigation | FastAPI, six screens, lab mode | 6 | Local web interface | API tests, UI smoke test | An analyst can triage, verify and conclude an incident without the command line |
| 10. Memory forensics (advanced) | Memory evidence | Capture procedure, Volatility 3 adapter, evidence records, linking | 8 | Memory evidence module | Sample image tests | Memory-confirmed findings and memory-only findings appear in an incident |
| 11. LLM copilot (experimental) | Readable summaries | Validator, injection tests, evaluation of unsupported claims | 9 | Optional summary feature | Citation validator tests, injection cases | Unsupported-claim rate measured and published |
| 12. Release | Something others can use | Documentation, demo video, blog post, tagged release | 7, 9 | Public repository and write-up | Fresh-clone rebuild test | A stranger can rebuild the lab and reproduce the headline results from the README |

## 33. MVP

The MVP is the smallest version that still shows the central idea: *a scripted attack, detected, linked into one story, and scored against ground truth*.

**Included**

- A lab with DC01, two workstations and one server, with Sysmon, Security and PowerShell logging (lab as code can be partly manual at this stage).
- Ingestion of EVTX into the normalised schema, DuckDB and Parquet storage, with a parse-coverage report.
- Sigma-based detection through the SQL layer, with a small chosen rule set.
- Ground-truth recording for scenario S1 and the finding-level scorer.
- A simple correlation engine using only the strong link types (process, authentication, network).
- One Markdown or HTML incident report with a timeline and evidence references.
- A README that explains the lab and how to rerun scenario S1.

**Excluded**

Behavioural hunt library beyond two or three hunts, forensic artefact parsing, memory analysis, web interface, API, LLM, baseline comparison against other tools, ATT&CK heatmap, multiple scenarios beyond S1 and S2.

**What it can demonstrate.** A reproducible demo: run the scenario, see which steps were detected, see them joined into one incident, and see a score. That is already ahead of most portfolio projects that stop at rules.

**Remaining limitations.** Few scenarios and few runs, so the numbers are indicative only; no false-positive baseline of any size; no forensic confirmation; results depend on a hand-built lab.

## 34. Strong portfolio version

The portfolio version turns a working demo into a body of evidence. The difference is not more features; it is more rigour, more scenarios, and a clean public package.

| Dimension | MVP | Strong portfolio version |
| --- | --- | --- |
| Lab | Partly manual | Fully rebuildable from the repository |
| Scenarios | S1 and S2 | S1 to S6 with variants, at least five runs each |
| Detection | Sigma subset, 2 or 3 hunts | Sigma subset plus 6 to 9 hunts, each with a hypothesis and measured false-positive rate |
| Correlation | Strong links only | Full link model, hub suppression, link precision and recall reported |
| Forensics | None | Registry, Prefetch, Amcache and MFT evidence with *confirms / contradicts / context* links; log-clearing scenario |
| Evaluation | Finding-level scores | Full experiment set: variants, benign baseline, ablations, hold-out scenarios, intervals |
| ATT&CK | Tags | Four coverage numbers and a heatmap |
| Comparison | None | Fair comparison with two open-source tools in two configurations |
| Interface | Command line and report | Six investigation screens plus lab mode |
| Quality | Basic tests | CI, golden-file and attack-replay tests, regression checks on scores |
| Documentation | README | Methodology, architecture decision records, reproduction guide, limitations |
| Presentation | Screenshot | Demo video (attack to scored incident), blog post, tagged release |

**What a reviewer should be able to verify without trusting the author.** Rebuild the lab, run one command, and obtain the same scorecard within the stated variance; open any claim in an incident and reach the raw event; read the limitations section and find the weaknesses already stated.

**Headline claims it can support** (to be filled with measured values, never estimated in advance): step-level detection rate with intervals; false positives per host-hour on benign runs; link precision and recall; reduction in items reviewed after correlation; detection with and without forensic artefacts when logs are cleared.

**Build stopping point.** Everything in phases 0 to 9 and 12 of section 32 counts. If time runs short, drop the interface before dropping evaluation or documentation.

## 35. Advanced and research version

These additions are listed only where they add real technical or scientific value. Each is separable, so none is required to finish the portfolio version.

| Capability | Technical value | Cost | Verdict |
| --- | --- | --- | --- |
| Memory forensics module (section 17) | Evidence for credential-access and injection steps that logs miss | High: symbols, capture, runtime | Recommended first |
| Sigma correlation rules | Express simple multi-event conditions in the standard rule language instead of custom code | Medium | Recommended if the conversion layer supports it |
| Network telemetry (Zeek or Suricata) | An independent source of truth for lateral movement; measurable gain in link accuracy | Medium | Recommended |
| Telemetry-degradation and evasion tests | Shows how detection falls when sources are lost or attackers change behaviour; builds on the log-clearing scenario | Low to medium | Strongly recommended |
| Calibrated link scoring | Replace hand-set link strengths with scores fitted to labelled runs and compare with the rules | High: needs many labelled runs | Only with automated scenario generation |
| Near-real-time ingestion | Measure true detection latency instead of batch latency | High: live collection, streaming | Optional |
| Second lab with a different domain layout and Windows versions | Tests whether results generalise beyond the original lab | Medium | Recommended for a research claim |
| Analyst study (small, with consent) | The only valid evidence for claims about analyst time or accuracy | Medium: recruiting, ethics | Required for any such claim |
| Public labelled dataset and benchmark harness | Lets others score their own tools against step and link labels | Medium | Recommended |

**Not recommended**

- Graph database, Kubernetes, multi-tenant deployment: scale features with no scientific payoff.
- Unsupervised anomaly detection "with AI" without ground-truth labels: it cannot be evaluated honestly.
- Automatic remediation: moves the project into SOAR territory, which section 4 excludes.
- Linux, macOS or cloud investigation: dilutes the Windows and Active Directory depth that makes the project credible.

**Research framing.** If developed further, the work reads best as an evaluation paper or technical report: the problem (evidence-linked reconstruction is rarely measured), the method, the lab and scenarios, the metrics, the baseline comparison, and an honest limitations section.

## 36. Testing and quality assurance

Testing has one extra job in this project: protecting the measurements. A change that quietly lowers recall or raises false positives must fail the build, not surface months later.

| Test type | What it checks | Example |
| --- | --- | --- |
| Unit | Small functions in isolation | Timestamp conversion to UTC, entity-key derivation |
| Property-based | Rules that must hold for any input | Normalising then serialising a timestamp loses no precision label; deduplication never merges events from different hosts |
| Parser | EVTX records map to the schema | Golden file: a known EVTX yields the expected normalised events and a known parse-coverage figure |
| Detection | Each rule and hunt on fixtures | A fixture with one known match and one near-miss per rule; conversion failures must be reported |
| Behavioural-hunt | Sequences and baselines | Fixture sequences with a benign explanation that must not trigger |
| Correlation | Link proposals and sequences | Hand-labelled finding sets with the expected links, including a case that must *not* link |
| Forensic | Artefact parsers and evidence linking | Sample hives and artefacts with known values; a missing artefact becomes a recorded gap |
| Integration | Stage-to-stage contracts | Output of ingest is accepted by the store; unknown schema versions are refused |
| API | Endpoints and permissions | Only status and notes are writable; unknown IDs return errors, not data |
| End-to-end | The whole pipeline on a recorded run | Bundle in, incident and scorecard out, matching a stored golden report |
| Attack replay | Detection of recorded scenario runs | Stored evidence bundles from S1 to S6 are re-analysed in CI, with no live lab needed |
| Regression (scores) | Measurement stability | Recall, precision and false-positive rate compared with a stored baseline; a drop beyond a set tolerance fails the build |
| Performance | Time and memory against data size | Fixed dataset sizes, results recorded per release |
| False-positive | Benign activity | The benign-twin and background bundles must stay below the recorded false-positive ceiling |
| Security | Hostile input handling | Malformed EVTX, extremely long fields, log entries containing script or prompt text |

**How changes are validated without breaking things**

1. A pre-commit run applies formatting, linting and type checks (Ruff and mypy).
2. Continuous integration runs unit, parser, detection, correlation and API tests, then the attack-replay and score-regression tests on stored bundles.
3. A change to a rule, hunt or threshold must include a before-and-after scorecard; the score-regression baseline is updated only deliberately, in the same change.
4. Runs are deterministic: fixed seeds, pinned dependency versions, configuration hash in every output.
5. A full live-lab rerun is done before each tagged release and before publishing numbers.

**Fixture policy.** Small curated bundles live in the repository; large run bundles are release artefacts with manifests. No real data is ever used.

## 37. Security of TraceHound itself

A tool that reads attacker-influenced data and runs next to attack emulation is itself a target. The main principle is that **everything TraceHound reads is untrusted input**: log text, file names, registry values and memory contents may all have been written by an attacker.

| Risk | Why it matters here | Controls |
| --- | --- | --- |
| Lab isolation failure | Emulation tools could reach real networks | Host-only virtual network, no bridged adapters, egress blocked at the hypervisor, snapshot restore before and after each run, no shared folders or clipboard. Only published emulation frameworks are used, never real malware |
| Excess privilege | A compromised analysis host could pivot into the lab | ANALYST01 holds no domain admin credentials; the collector uses a dedicated lab account; lab credentials are never reused anywhere else |
| Secrets | Lab passwords and any API keys can leak through Git | Secrets live in an untracked file or environment variables; secret scanning in CI; `.gitignore` blocks evidence and credentials |
| API exposure | The API serves evidence and findings | Bind to localhost by default, token authentication, restricted cross-origin settings, input validation, no file paths accepted from clients |
| Authorisation | Anyone with API access could alter conclusions | Two roles (viewer, analyst); only status and notes writable; every change in an audit log |
| Data handling | Reports and evidence may contain sensitive content if reused | Lab and synthetic data only; real-world data is out of scope; vault permissions and retention rules documented |
| Malicious artefacts | Crafted EVTX, hives or memory images can crash or exploit parsers, or exhaust memory | Parse in a low-privilege, resource-limited process (container or separate user), time and memory caps, fuzz the parsers, never execute or open collected binaries |
| Log injection | Log text can carry HTML, script, terminal escape codes or spreadsheet formulas | Auto-escaping in templates and UI, a content security policy, stripping control sequences in the command line output, neutralising formula characters in CSV export |
| Arbitrary code and query execution | Hunts are code, and rules compile to SQL | Load hunts only from the trusted repository; safe YAML loading; no deserialising untrusted pickles; rule fields checked against an allow-list and values passed as query parameters, never concatenated |
| Evidence tampering | Altered evidence would invalidate results | SHA-256 manifests, read-only vault permissions, hash verification on every load, signed manifests for released datasets |
| Dependency and supply chain | Compromised or buggy packages and rule sets | Pinned versions with hashes in a lock file, dependency auditing in CI, signature or checksum verification for downloaded tools such as Sysmon, review of imported community rules before use |
| AI-specific | Prompt injection through logs, leakage, hallucination | Controls in section 27; the feature is off by default |

**Fail-safe behaviour.** On any parse error, hash mismatch or unknown schema version, the pipeline stops and reports, rather than continuing with partial or altered data.

## 38. Resource requirements

Figures below are planning estimates for one developer on a powerful personal computer. They were not measured; replace them with real numbers after the first lab runs (section 32, phase 1).

| Resource | Minimum | Recommended | Notes |
| --- | --- | --- | --- |
| CPU | 8 cores with hardware virtualisation (VT-x or AMD-V) | 12 or more cores | Seven VMs run together; analysis of a run is light on CPU |
| RAM | 32 GB (small ANALYST01, Linux server off when idle) | 64 GB | The lab VMs use about 40 GB as specified in section 9 |
| Storage | 500 GB SSD | 1 TB NVMe | VM disks about 300 GB thin-provisioned; snapshots and evidence bundles add more; keep memory images only for selected runs (about 4 GB per host) |
| Expected data volume | 10^5 to 10^6 events per scenario run (to be measured) | Same | Parquet compresses heavily; DuckDB handles this on a laptop |
| Virtualisation | One hypervisor: Proxmox, VMware Workstation or Hyper-V | Same, with scripted snapshots | Choose by what is already installed |
| Development environment | Python 3.11 or newer, Node.js for the interface, Git, a code editor | Add Docker for services such as the API in tests | pySigma 2.0 needs Python 3.11 or later; the DuckDB package needs 3.10 or later |
| GPU | None | None for the core | Optional for the LLM feature: a local model needs a GPU with enough memory for the chosen model, or an API service on lab data |
| Cloud | None required | Free CI runners for tests | The lab itself stays local and isolated |
| Software licences | Windows evaluation images (time-limited) | Rebuild scripts ready | Evaluation images expire, with a period that depends on the edition (check at download), so the lab must be rebuildable from code, not nursed by hand |

**Time-critical resource.** Not hardware but patience for lab troubleshooting. The first working domain with correct logging typically absorbs more time than any later phase, which is why section 39 budgets it explicitly.

## 40. Common failure modes

Most failures of projects like this come from scope and measurement, not from missing features. The three most likely here are a lab that never becomes reproducible, an evaluation that flatters the system, and a dashboard built before anything worth showing exists.

| Failure mode | How it shows up | Prevention |
| --- | --- | --- |
| Overengineering | Plug-in frameworks and abstractions before one working hunt exists | Build the MVP slice end to end first; add abstraction only on the second use |
| Unnecessary technologies | A graph database, message queue or container platform for lab-sized data | Keep the stack of section 41; every new dependency needs an architecture decision record |
| Scope creep | Linux, cloud, response automation, more dashboards | The boundaries in section 4; a parking-lot list for ideas that are not in the current phase |
| Weak detection logic | Rules that fire only on the author's own scenarios | Variation runs, hold-out scenarios, public attack log samples |
| Poor telemetry | Missing command lines, tiny logs, wrong audit policy | Lab health check before every run; expected-evidence check marks runs invalid rather than missed |
| Insufficient ground truth | Scores built from memory or after-the-fact judgement | Runner-written ground truth, written before analysis, hashed |
| Unrealistic evaluation | Quiet benign baseline, tuned tolerances, author-written rules and attacks | Fixed matching rules, long benign runs, frozen rules before hold-out tests, intervals on small samples |
| Excessive false positives | Analyst drowns in findings | Per-rule measured precision, confidence tied to corroboration, correlation reduces items to review, allowlists with expiry |
| Weak forensic integration | Artefacts parsed but never tied to findings | Evidence records with relation to findings; the log-clearing scenario proves their value |
| Meaningless ATT&CK mapping | Every rule tagged, nothing tested | Four separate coverage numbers; coverage counted only for emulated and detected techniques |
| Dashboard-first development | Pretty charts over unvalidated data | The interface is phase 9; the evaluator is built in phase 3 |
| Poor architecture | Modules that read each other's internals | Typed records at stage boundaries; each stage consumes files, not objects |
| Poor documentation | A repository only its author can run | Methodology, schemas, architecture records and a fresh-clone rebuild test before release |
| Unsupported novelty claims | "First" or "new" statements that a tool search would refute | Section 29: claim a reproducible evaluation, cite related tools, state limits |
| Unclear system boundaries | Drift into building a SIEM, EDR or SOAR | One-line test from section 4: if it does not turn evidence into a verified incident or help measure accuracy, it stays out |

## 41. Final technology stack

One stack, with no alternatives. Versions current on 5 October 2026 were: pySigma 2.0.0, DuckDB 1.5.6, Volatility 3 2.28.2, Sysmon 15.22 and ATT&CK v19. Pin whatever is current when the project starts and re-verify then.

| Layer | Technology | Purpose | Required / Optional | Reason |
| --- | --- | --- | --- | --- |
| Language | Python 3.11+ | All backend logic | Required | DFIR ecosystem is Python; pySigma 2 requires 3.11 |
| Event store | DuckDB over Parquet | Storage and SQL queries for events and records | Required | In-process, fast, no server |
| Rule engine | Sigma through pySigma, with a thin DuckDB translation layer | Rule-based detection | Required | Community-standard rules, portable |
| EVTX parsing | Rust-based EVTX parser with JSON output | Fast parsing of event logs | Required | Speed at millions of records |
| Telemetry | Sysmon (pinned) with a maintained config, Windows advanced audit policy, PowerShell logging | Evidence generation | Required | Process, network, authentication and script visibility |
| Schemas and config | Pydantic models; YAML configuration loaded safely and hashed | Typed records and reproducible runs | Required | Validation and provenance |
| Correlation | NetworkX | Entity graph and sequence building | Required | No server, adequate at lab scale |
| ATT&CK data | Official STIX release with `mitreattack-python` | Techniques, tactics, coverage | Required | Always matches the pinned version |
| Emulation | Atomic Red Team (Invoke-AtomicRedTeam) and Caldera | Scripted attacks with recorded ground truth | Required | Technique-level tests and multi-step chains |
| Reports | Jinja2 templates; WeasyPrint for PDF | Incident and evaluation reports | Required | Reproducible, diff-friendly |
| Testing and quality | pytest, Hypothesis, Ruff, mypy, pre-commit | Correctness and score protection | Required | Light and standard |
| CI | GitHub Actions | Automated tests and replay checks | Required | Free for public repositories |
| Dependency management | uv with a hashed lock file | Reproducible environments | Recommended | Fast and pinned |
| Lab as code | Packer and Ansible on the existing hypervisor (Proxmox, VMware Workstation or Hyper-V) | Rebuildable lab | Recommended | Reproducibility; evaluation images expire |
| Registry and disk artefacts | A registry parsing library with MFT, Prefetch and Amcache parsers | Durable evidence | Recommended | Survives log clearing |
| API | FastAPI | Serves incidents, findings and evidence | Recommended | Typed and documented |
| Interface | React, TypeScript, Vite | Investigation screens and lab mode | Recommended | Best fit for drill-down |
| Memory forensics | Volatility 3 | Memory evidence | Optional | Standard framework |
| Comparison baselines | Hayabusa and Chainsaw | Evaluation only | Optional | Fair comparison under section 24 |
| SIEM | Wazuh | Realism beside the system | Optional | Free; not a dependency |
| LLM | One model behind the validator of section 27 | Incident summaries | Experimental | Off by default |

## 42. Final architecture

Before the final diagram, a formal design review of the concept as first proposed (a hunting engine with memory forensics and a dashboard) and of the design above. Each finding led to a change that is already reflected in this document.

| Category | Finding | Correction made |
| --- | --- | --- |
| Contradiction | The first build order put memory forensics and the dashboard before attack emulation and scoring | Evaluator moved to phase 3; memory forensics moved to the advanced version; interface is phase 9 |
| Contradiction | The idea of a Python-only parser sat beside the claim of handling large logs | A compiled EVTX parser is used from the start |
| Contradiction | "Reads raw logs, no SIEM dependency" versus a Wazuh-centred lab | Wazuh is optional and never a dependency |
| Missing requirement | Nothing stopped detection code from seeing ground truth | Ground truth stored apart and unreadable to analysis code |
| Missing requirement | No benign baseline, so false positives could not be measured | Benign twin scenario and long background runs (section 21) |
| Missing requirement | No rule for runs where the attack did not actually execute | Validity check; invalid steps are excluded and counted |
| Missing requirement | Dropped or unparsed records could silently inflate scores | Parse coverage reported with every run |
| Missing requirement | Clocks, ATT&CK version and tool versions unrecorded | Time sync to DC01, pinned versions, configuration hash in every output |
| Missing requirement | Lab images expire and cannot be nursed by hand | Lab as code (Packer and Ansible) |
| Unnecessary component | Graph database, message queue, SIEM in the core, real-time ingestion, Plaso as a dependency | Removed from the core; NetworkX, files and DuckDB suffice |
| Architectural weakness | Sigma rules do not compile to DuckDB out of the box | Budgeted a translation layer and a conversion-failure report |
| Architectural weakness | Hand-set link strengths may overfit the author's scenarios | Hold-out scenarios; calibrated scoring only as an advanced option |
| Architectural weakness | Hub suppression depends on a good clean baseline | Baseline runs are a required, recorded input |
| Security risk | Attacker-controlled log text can attack the UI, reports, parsers and any LLM | Section 37 controls; the LLM is optional and isolated |
| Scalability problem | Batch analysis of lab-sized data only | Stated openly; no scale claims; a scale test reports the trend |
| Scope problem | Six scenarios, variants and repeated runs is a large evaluation workload | Phase gates, an MVP slice, and the portfolio stopping rule of section 34 |
| Research weakness | Novelty claims would not survive a tool search (Velociraptor methodology, Hayabusa, Chainsaw) | Contribution narrowed to measured, evidence-linked reconstruction (section 29) |
| Research weakness | One lab, author-written attacks, no user study | A second lab and an analyst study are listed as needed for any stronger claim |
| Evaluation weakness | Tunable tolerances, small samples and excluded runs can flatter results | Fixed matching rules, intervals, and reporting of excluded runs |

**Corrected architecture in one paragraph.** Lab hosts produce telemetry and the runner writes ground truth to a separate store. A collector hashes evidence into a vault. Ingestion parses and normalises it into Parquet, queried through DuckDB. Sigma rules and behavioural hunts write findings; correlation links findings into sequences; the forensics module attaches artefacts as evidence; the timeline and incident manager assemble the story. Reports and the interface read the results, and the evaluator alone compares incidents with ground truth. Optional parts (SIEM, memory, LLM) attach at the edges and nothing in the core depends on them.

<!-- DIAGRAM image4 -->
> **[Diagram not embedded]** `word/media/image4.png` in the DOCX. Alt text: final architecture · 12 components, 3 stores
>
> **Derived transcription (not source text):** labels and arrows visible in the diagram only.
>
> - Ground truth / separate store
> - Attack runner / Atomic, Caldera
> - Lab hosts / Sysmon + Windows
> - Collector / SHA-256 manifest
> - Evidence vault / read-only
> - Ingestion / parse, normalise
> - Event store / DuckDB + Parquet
> - Detection / pySigma, hunts
> - Correlation / NetworkX graph
> - Forensics / artefact parsers
> - Incident engine / timeline, status
> - Reports / Jinja2, WeasyPrint
> - API and UI / FastAPI, React
> - Evaluator / scores vs truth
> - Optional edge / SIEM export, memory forensics, LLM / attach to results, never needed by the core
>
> - Attack runner → Ground truth
> - Attack runner → Lab hosts → Collector → Evidence vault → Ingestion → Event store → Detection → Correlation → Forensics → Incident engine → Reports → API and UI
> - Incident engine → Evaluator
> - Ground truth → Evaluator ("only the evaluator reads it")
> - Optional edge ⇢ Reports
> - Optional edge ⇢ API and UI
>

final architecture · 12 components, 3 stores

The final architecture: a one-way pipeline from lab to incident, three stores, analyst-facing outputs on the right, and the evaluator fed by the incident engine and the separate ground-truth store.

## 43. TraceHound completion checklist

Tick items as they are finished. Items in the portfolio version are unmarked; items that belong only to the advanced version are labelled *(advanced)*.

**Environment**

- ☐ Hypervisor chosen and virtualisation enabled
- ☐ Seven VMs defined with the resources in section 9
- ☐ Baseline snapshots taken for every VM
- ☐ Lab rebuild scripts (Packer, Ansible) run from a clean state

**Networking**

- ☐ Isolated host-only network with no route to the LAN or internet
- ☐ No bridged adapters, shared folders or clipboard sharing
- ☐ Egress blocked at the hypervisor; tested
- ☐ Time sync to DC01 verified on every host

**Windows**

- ☐ Workstations and servers built and domain-joined
- ☐ Pinned Sysmon configuration deployed
- ☐ Event log sizes raised; UTC time zone set

**Active Directory**

- ☐ Domain, OUs, accounts and groups created as in section 10
- ☐ Intentional weaknesses documented as lab-only
- ☐ Audit policy, command-line auditing and PowerShell logging applied by Group Policy

**Telemetry**

- ☐ Every required event type confirmed present in a test run
- ☐ Lab health-check script passes before each run

**Collection**

- ☐ Collector exports logs and artefacts and writes a SHA-256 manifest
- ☐ Evidence vault is read-only to analysis code; chain-of-custody log written

**Ingestion**

- ☐ Manifest verification stops the run on mismatch
- ☐ EVTX parsing with quarantine file for unparseable records

**Normalisation**

- ☐ Event schema documented and versioned
- ☐ Field maps for Sysmon, Security, System and PowerShell channels
- ☐ Parse-coverage report produced for every run

**Storage**

- ☐ Parquet partitions by run and source; DuckDB views
- ☐ Rebuild of the store from Parquet tested

**Detection**

- ☐ Sigma to SQL layer with a conversion-failure report
- ☐ Rule set pinned and licence noted
- ☐ Per-rule false-positive count stored

**Behavioural hunting**

- ☐ Hunt framework with hypothesis and benign-explanation fields
- ☐ 6 to 9 hunts implemented
- ☐ Baseline builder using clean runs only

**Correlation**

- ☐ Link types and strengths implemented as configuration
- ☐ Hub suppression and cross-host rule implemented
- ☐ Unattached findings reported

**ATT&CK**

- ☐ ATT&CK version pinned and loaded from official data
- ☐ Tag, test, detection and robust coverage computed separately
- ☐ Heatmap generated

**Attack emulation**

- ☐ Scenarios S1 to S6 defined with expected evidence and detections
- ☐ Variants defined for each scenario
- ☐ At least five runs per scenario and variant

**Ground truth**

- ☐ Runner writes ground truth before analysis; file hashed
- ☐ Validity check marks invalid steps
- ☐ Analysis code cannot read ground truth

**Evaluation**

- ☐ All metrics and formulas of section 23 implemented
- ☐ Seven experiments run and recorded with intervals
- ☐ Comparison with two open-source tools under the fair protocol
- ☐ Hold-out scenarios run after the rule set was frozen

**Forensics**

- ☐ Registry, Prefetch, Amcache and MFT parsers
- ☐ Evidence records linked to findings with relations
- ☐ Log-clearing scenario reconstructs from artefacts
- ☐ Memory forensics module *(advanced)*

**Timeline**

- ☐ Timestamp normalisation, ordering, deduplication
- ☐ Source attribution and confidence per entry

**Incident model**

- ☐ Incident opening rules implemented
- ☐ Status lifecycle with audit log

**Reporting**

- ☐ Incident report template with evidence references on every claim
- ☐ Evaluation report template
- ☐ HTML, PDF and JSON outputs

**API**

- ☐ Read endpoints for incidents, findings, evidence, evaluation
- ☐ Writable status and notes only; token authentication

**User interface**

- ☐ Six screens and lab mode
- ☐ Every displayed claim links to its evidence

**Testing**

- ☐ Unit, parser, detection, correlation, forensic, API tests
- ☐ Attack-replay and score-regression tests in CI
- ☐ False-positive ceiling test

**Security**

- ☐ Parsers run in a resource-limited low-privilege process
- ☐ Output escaping and content security policy
- ☐ Secret scanning and dependency auditing in CI
- ☐ Prompt-injection test cases *(advanced, if LLM included)*

**Documentation**

- ☐ README, methodology, architecture and schemas
- ☐ Architecture decision records
- ☐ Limitations section stating weaknesses

**Demonstration**

- ☐ Demo video: attack to scored incident
- ☐ Blog post describing method and results

**Release**

- ☐ Fresh-clone rebuild and rerun reproduces headline results
- ☐ Tagged release with versions, manifests and licences
- ☐ Raw evidence excluded from the repository

## 44. Final project summary

1. **What TraceHound is.** An evidence-first investigation and evaluation engine for Windows and Active Directory. It reconstructs attacks from telemetry and forensic artefacts and measures its own accuracy against recorded ground truth.
2. **The problem it solves.** Isolated alerts do not tell analysts what happened. Linking them by hand is slow, and few projects can show how well their detection really works.
3. **Central workflow.** Scripted attack in an isolated lab, then collection, normalisation, detection, correlation, forensic evidence, unified timeline, incident, report, and scoring against ground truth.
4. **Architecture.** A file-based pipeline around a DuckDB and Parquet event store and a read-only evidence vault, with Sigma and behavioural detections, an entity-graph correlation engine, an evidence model, and an evaluator that alone can see ground truth.
5. **Strongest legitimate differentiator.** Measured reconstruction: link precision and recall, step detection with intervals, and four separate ATT&CK coverage numbers, produced by a reproducible lab. It does not claim to invent Sigma hunting, timelines or chain reconstruction, which Hayabusa, Chainsaw, Timesketch and the Velociraptor methodology already cover.
6. **Limitations.** Batch analysis on lab-sized data; one lab and author-written scenarios unless a second lab and an analyst study are added; correlation tuned by hand; memory forensics and the LLM only as advanced options; no claims about analyst time without a study.
7. **Expected final capabilities.** Rebuild the lab with one command; replay six scenarios with variants; produce incidents with evidence-linked timelines and reports; output a scorecard, a coverage heatmap and a comparison with two open-source tools; investigate through a six-screen interface.
8. **Recommended build order.** Contracts (schemas and ground truth), lab, ingest and store, detection with the first evaluator, behavioural hunts, correlation, timeline and incidents, full evaluation, forensic artefacts, API and interface, then memory forensics and the LLM only if time remains.
9. **What makes it technically impressive.** Cross-source correlation by process, authentication and network links; a ground-truth system with validity checks and leak-proof separation; rule conversion to SQL; an evidence model with confirm, contradict and gap handling; a regression-protected scoring pipeline.
10. **What makes it research-defensible.** A stated, testable thesis; fixed matching rules; benign baselines; hold-out scenarios; intervals on small samples; fair baseline comparison; honest limitations; reproducibility from a fresh clone. The claim is a reproducible evaluation, not a first.

Estimated effort: about 580 hours (420 to 865) for the strong portfolio version, 39 weeks at 15 hours a week.

## Sources

Versions and project status were checked on 5 October 2026 and may have changed since.

- [MITRE ATT&CK updates](https://attack.mitre.org/resources/updates/)
- [Hayabusa](https://github.com/Yamato-Security/hayabusa)
- [Chainsaw](https://github.com/WithSecureLabs/chainsaw)
- [Velociraptor releases](https://github.com/Velocidex/velociraptor/releases)
- [Volatility 3 on PyPI](https://pypi.org/project/volatility3/)
- [DuckDB on PyPI](https://pypi.org/project/duckdb/)
- [pySigma on PyPI](https://pypi.org/project/pysigma/)
- [Sysmon](https://learn.microsoft.com/sysinternals/downloads/sysmon)
- [SigmaHQ rules](https://github.com/SigmaHQ/sigma)
- [Timesketch](https://github.com/google/timesketch)
- [Plaso](https://github.com/log2timeline/plaso)
- [MITRE Caldera documentation](https://caldera.readthedocs.io)
- [Invoke-AtomicRedTeam](https://github.com/redcanaryco/invoke-atomicredteam)
