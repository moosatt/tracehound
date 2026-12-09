# Tracehound

An open-source threat hunting and DFIR (digital forensics and incident response) engine for Windows and Active Directory environments.

**Status: early stage.** This repository currently holds the project vision and design. Code will be added as each component is built and tested in a lab.

## Goal

Give small SOC teams and students a free, transparent way to hunt for attacker behaviour in Windows/AD telemetry, map what is found to MITRE ATT&CK, and measure how well their detections actually work.

## Planned components

**Hunt engine:** run hypothesis-driven hunts over Windows event logs and AD data.

**ATT&CK mapping:** tag every finding with the matching technique.

**Attack emulation:** safe, lab-only simulations that generate test telemetry.

**Detection scoring:** report which techniques are detected, missed or noisy.

**Incident reports:** export findings as a clear, readable report.

## Roadmap

First define the hunt rule format and ATT&CK mapping. Then build the log collector and the first set of hunts. After that add emulation scenarios and detection scoring, and finally report export, a demo video and a write-up.

## Safety

All emulation is intended for isolated lab environments that you own. Do not run it against systems you do not have permission to test.

## About the author

Built by Moosa Thalakkat, a Cyber Security and Digital Forensics graduate (First Class, Middlesex University Dubai) with SC-200, Security+, BTJA and eJPTv2. Feedback and contributions are welcome via issues.
