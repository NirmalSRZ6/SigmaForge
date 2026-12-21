# SigmaForge 0.4.0 | Completion report

13 December 2026 · Windows local development · Phase 4 stopping point

The existing Phase 1 implementation was extended in place. No repository, remote, deployment, paid service, live log collection or offensive operation was used. No Phase 5 or 6 work is included.

## Phase checklists

### Phase 2 · Rule generation and validation

- [x] Reviewed the 40 original project files, ran all nine existing tests, verified SQLite integrity and confirmed live browser connectivity before editing.
- [x] Added metadata and detection overrides, deterministic idea matching, editable generated YAML, highlighted key preview, clipboard support and YAML import and download.
- [x] Added bounded safe parsing, pySigma validation, policy checks and feedback. Unsupported input is rejected and unknown ATT&CK mappings are flagged for review.
- [x] Added persistent search, filtering, pagination, editing, duplication, confirmed deletion and testing from the library.
- [x] Validated all 17 bundled entries. Passed 23 backend tests and frontend type checking before Phase 3.

### Phase 3 · Synthetic testing

- [x] Implemented 17 seeded scenarios, independent labels, controlled benign lookalikes, normalized source matching and limited local JSON and JSONL import.
- [x] Added named selections, field conditions, time windows, counts, ordered correlation and explicit unsupported-feature errors.
- [x] Added the lab, event inspection, saved snapshots, reruns, history filtering and removal.
- [x] Verified event-level and scenario-level calculations, missing labels and undefined values. Passed 59 backend tests and frontend type checking before Phase 4.

### Phase 4 · Dashboard and exports

- [x] Connected ten responsive pages to application data. The dashboard shows rule and event totals, validation, severity distribution, detection outcomes, the latest confusion matrix, recent tests, local technique coverage and health.
- [x] Added eight locally documented techniques, rule associations, completed test counts and latest results, with links and version information.
- [x] Added CSV, JSON and PDF test exports plus settings for the default generator quantity, dark accent and confirmed history clearing.
- [x] Verified the Windows launcher lifecycle, original database migration, build, automated suites and end-to-end browser workflow.

## File inventory

New backend sources include api/rules.py, api/lab.py, detection/engine.py, services/catalog.py, services/validation.py, services/synthetic.py and services/reports.py under backend/app. Added tests/conftest.py, test_rules.py, test_engine.py and test_reports.py under backend. Updated requirements.txt, app/main.py, app/database/sqlite.py and tests/test_api.py. Existing health model and endpoint remain in place.

New frontend sources include Dashboard.tsx, Lab.tsx, Rules.tsx, common.tsx, format.ts and workspace.css under frontend/src. Added frontend/biome.json and frontend/tests/format.test.mjs. Updated package.json, its lockfile, main.tsx, Health.tsx, mark.svg and the existing styles and terrain formatting. Updated .github/workflows/ci.yml, README.md and docs/ARCHITECTURE.md. Added this report. Runtime files, caches, installed dependencies, verification screenshots and disposable test databases are excluded from this inventory.

```text
SigmaForge/
|-- .github/workflows/ci.yml
|-- .gitignore
|-- README.md
|-- Start-SigmaForge.bat
|-- Stop-SigmaForge.bat
|-- compose.yaml
|-- scripts/launcher.py
|-- backend/
|   |-- .dockerignore
|   |-- .env.example
|   |-- Dockerfile
|   |-- requirements.txt
|   |-- requirements-dev.txt
|   |-- app/
|   |   |-- __init__.py
|   |   |-- main.py
|   |   |-- api/{__init__.py,health.py,rules.py,lab.py}
|   |   |-- database/{__init__.py,sqlite.py}
|   |   |-- models/{__init__.py,health.py}
|   |   |-- detection/{__init__.py,engine.py}
|   |   `-- services/{__init__.py,catalog.py,validation.py,synthetic.py,reports.py}
|   `-- tests/{conftest.py,test_api.py,test_rules.py,test_engine.py,test_reports.py}
|-- frontend/
|   |-- .dockerignore
|   |-- Dockerfile
|   |-- biome.json
|   |-- index.html
|   |-- package.json
|   |-- package-lock.json
|   |-- tsconfig.json
|   |-- vite.config.js
|   |-- tests/format.test.mjs
|   `-- src/
|       |-- main.tsx
|       |-- common.tsx
|       |-- format.ts
|       |-- Dashboard.tsx
|       |-- Rules.tsx
|       |-- Lab.tsx
|       |-- Health.tsx
|       |-- Terrain.tsx
|       `-- style.css, workspace.css, mark.svg
|-- rules/.gitkeep
|-- synthetic-logs/.gitkeep
|-- reports/.gitkeep
`-- docs/{ARCHITECTURE.md,PHASE-1.md,PHASES-2-4.md}
```

## Storage

The original database migrated from SQLite user_version 0 to 3. The Phase 1 metadata row remained unchanged. The rules table stores UUID, title, YAML, category, severity, validation status, creation and modification dates, tags and example flag. The datasets and runs tables store summaries, event data, rule snapshots, results, execution time, status and errors. Reinitialization kept 17 valid entries without duplicates. Integrity check returned ok. There were zero datasets and zero history entries in the original workspace after migration. All browser experiments used isolated files under .run.

## API endpoints

All paths use the `/api/v1` prefix. Send JSON with Content-Type application/json. Swagger at /docs shows the request shapes.

| Method | Path | Result |
| --- | --- | --- |
| GET | /health | API version and SQLite availability |
| GET | /templates | Template list, normalized sources and ATT&CK metadata |
| POST | /generate | Idea or template plus optional overrides to YAML |
| POST | /validate | Structural check, metadata, warnings and limits |
| GET, POST | /rules | List or save validated YAML |
| GET, PUT, DELETE | /rules/{id} | Read, replace with the same UUID or remove |
| POST | /rules/{id}/duplicate | Copy with fresh UUIDs |
| GET | /rules/{id}/download | YAML attachment |
| GET | /scenarios | Scenario, source, suggested template and mapping |
| GET, POST | /datasets | List summaries or generate a seeded dataset |
| POST | /datasets/import | Parse JSON or JSONL in the text field |
| GET, DELETE | /datasets/{id} | Inspect events or remove the dataset |
| GET, POST | /runs | List summaries or execute yaml against a dataset ID in dataset |
| DELETE | /runs?confirm=true | Clear every test and snapshot |
| GET, DELETE | /runs/{id} | Inspect or delete a saved test |
| POST | /runs/{id}/rerun | Execute the stored YAML and event snapshot again |
| GET | /runs/{id}/export/{format} | Download csv, json or pdf for a completed run |

Validation returns HTTP 200 with a valid flag. Invalid writes and unsupported tests return 422. Successful creates return 201 and deletes 204. Missing records return 404, conflicting IDs 409 and excessive request sizes 413.

## Rule profile and examples

The 13 detection examples cover failed and successful Windows logins, Office-parent and encoded PowerShell, local accounts, administrator membership, Windows log clearing, scheduled tasks, temporary-directory processes, outbound network traffic, service installation, sensitive file access and a single SSH failure. Four correlation bundles cover repeated Windows failures, repeated SSH failures, repeated failures followed by success and distinct-account spraying indicators. The underlying linked documents do not inflate the library count.

Supported features include case-insensitive exact and wildcard comparisons, contains, startswith, endswith, exists, integer matching, multiple named selections, lists, parentheses, and/or/not, event_count, value_count and temporal_ordered. Unsupported features include arbitrary Sigma conversion pipelines, regex, chained modifiers, keyword lists, quantifiers, legacy aggregation syntax, external references and general correlation graphs. Only self-contained bundles with supported field mappings run. See [the execution contract](ARCHITECTURE.md) for precise limits and scoring.

The generator offers normal authentication, brute-force indicators, failures then success, password spraying indicators, suspicious PowerShell, encoded PowerShell, unauthorized account creation, administrator changes, security log clearing, suspicious scheduled tasks, unexpected processes, outbound activity, repeated SSH failures, Linux authentication anomalies, firewall activity, service installation and sensitive file access. Quantities are 10, 50, 100, 500 and 1,000. The seed, selected scenario and suspicious percentage determine the generated records.

## Local ATT&CK catalog

Technique descriptions are local summaries. Associations are hypotheses for investigation. A rule tag is evidence of mapping only. A test means a tagged rule snapshot was evaluated. Neither is proof of detection coverage. The catalog is deliberately limited to the following Enterprise techniques, verified against MITRE ATT&CK.

| Official MITRE technique | Technique version | Tactics |
| --- | --- | --- |
| [T1110 Brute Force](https://attack.mitre.org/techniques/T1110/) | 2.8 | Credential Access |
| [T1110.003 Password Spraying](https://attack.mitre.org/techniques/T1110/003/) | 1.8 | Credential Access |
| [T1059.001 PowerShell](https://attack.mitre.org/techniques/T1059/001/) | 1.6 | Execution |
| [T1136 Create Account](https://attack.mitre.org/techniques/T1136/) | 2.6 | Persistence |
| [T1098 Account Manipulation](https://attack.mitre.org/techniques/T1098/) | 2.8 | Persistence, Privilege Escalation |
| [T1685.005 Clear Windows Event Logs](https://attack.mitre.org/techniques/T1685/005/) | 1.0 | Defense Impairment |
| [T1053.005 Scheduled Task](https://attack.mitre.org/techniques/T1053/005/) | 1.8 | Execution, Persistence, Privilege Escalation |
| [T1543.003 Windows Service](https://attack.mitre.org/techniques/T1543/003/) | 1.6 | Persistence, Privilege Escalation |

The legacy T1070.001 tag is recognized with a warning and mapped to T1685.005 for coverage.

## Verification evidence

- Python 3.12.10, FastAPI 0.168.0, pySigma 1.5.1, PyYAML 6.0.4, ReportLab 4.5.1 and pytest 9.2.0. pip check found no dependency conflicts.
- Node 24.19.0, npm 11.17.0, React 19.3.1, Vite 7.3.8, TypeScript 5.9.3 and Biome 2.6.11. Project dependency versions are in the requirements files and npm lockfile.
- Final backend suite passed 71 tests. Two frontend unit tests verified undefined metric display and matched/unmatched partitioning. Biome lint, TypeScript and production build passed.
- Headless Edge tested rule generation, pySigma validation, saving, library selection, synthetic generation, lab execution, evidence inspection, technique mapping, exports, history rerun and the ten navigation pages. Tested widths were 1440, 390 and 320 pixels. Browser checks found no page overflow, console exceptions or HTTP failures on the successful workflow.
- Verified rule YAML, dataset JSON and JSONL, result CSV and JSON and a one-page PDF. JSON and JSONL records agreed. Both datasets were imported again in Edge, and the downloaded YAML was re-imported and validated. CSV had a header and ten rows. Tests also verified formula neutralization. The PDF was rendered for visual review. A reference copy is saved in reports/SigmaForge-example.pdf.
- Security measures include restricted loopback services, CORS and write origin checks, safety headers, short sanitized errors, bounded requests, flat event validation, safe YAML, fixed SQL, bound values, React text rendering and no shell execution of input. A limited source-pattern scan found no apparent credentials.

### Reproducible experiment

Use the idea “Detect suspicious PowerShell execution.” Choose the corresponding scenario, seed 42, 10 events and 30% suspicious activity. Labels are assigned in the generator. One approved event shares the suspicious observable fields.

| Event-level measure | Manual expectation | Actual |
| --- | ---: | ---: |
| Matched / unmatched | 4 / 6 | 4 / 6 |
| TP / FP / TN / FN | 3 / 1 / 6 / 0 | 3 / 1 / 6 / 0 |
| Accuracy | 90% | 90% |
| Precision | 75% | 75% |
| Recall | 100% | 100% |
| F1 | 85.71% | 85.71% |
| False-positive rate | 14.29% | 14.29% |
| False-negative rate | 0% | 0% |

The event_count test with three grouped failures ten seconds apart matched three contributors at a 20-second boundary and zero at 19 seconds. Each correlation dataset produces one binary prediction. The ordered test with three failures and a later success matched four contributing events. Two failures and a success did not satisfy the threshold.

## Starting the app

Double-click Start-SigmaForge.bat, keep its console open and visit [Overview](http://127.0.0.1:5173/). The API exposes [health](http://127.0.0.1:8000/api/v1/health), [Swagger](http://127.0.0.1:8000/docs) and [OpenAPI](http://127.0.0.1:8000/openapi.json). Double-click Stop-SigmaForge.bat to stop the launcher. See [README](../README.md) for fresh installation, Linux, macOS, Compose and test commands.

## Limits and unverified checks

The application is a local teaching lab with a restricted Sigma profile. It cannot establish intent, authorization or real-world accuracy. Missing independent labels suppress scoring. Snapshot history grows with each run. Deleting a source dataset does not delete retained run copies. Keep synthetic records only. OneDrive may independently synchronize the selected project folder. The PDF uses a compact Western font and short text fields. Use JSON for full long or Unicode values.

Docker was unavailable. Compose, Linux, macOS and remote GitHub Actions were not executed. The launcher was tested with automatic default-browser opening suppressed and Edge opened separately. Clipboard integration was not independently exercised. No known blocking failure remains in the tested Windows workflow. No external hosting or future phase work was performed.
