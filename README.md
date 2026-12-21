# SigmaForge

**Detection Engineering and Security Rule Testing Platform · v1.0.0**

[![Launch live demo](docs/live-demo.svg)](https://sigmaforge.onrender.com/)

**[Try SigmaForge in your browser](https://sigmaforge.onrender.com/)** without installing anything. Open Rule Library, search for Suspicious PowerShell execution, choose Test rule and generate ten Suspicious PowerShell events. Open the lab and run the test.

Use only fictional inputs. The demo processes your rules and events on Render. Tabs sharing the same session cookie share a workspace. Download your results before leaving. A restart or 30 minutes of inactivity resets the workspace. The [free service](https://render.com/docs/free) can sleep after 15 minutes without traffic, so the first visit may take about a minute. For persistent history, use the local installation.

Use the lab to turn a supported idea into Sigma YAML, inspect its structure with pySigma, run it on independently labeled synthetic events and examine false positives and misses. The 17 bundled examples are experimental teaching rules. Validation is a structural check. Production effectiveness requires separate evaluation.

[Watch the demo](docs/media/demo.mp4) | [First investigation](docs/USER_GUIDE.md) | [Release notes](CHANGELOG.md) | [Sample report](reports/SigmaForge-verified.pdf)

![Detection Lab showing the results of a ten-event synthetic test](docs/media/lab.png)

### What does a false positive look like?

In the ten-event PowerShell exercise, four events match the rule. Three carry suspicious labels. An approved process shares the same parent and image fields, so it matches too. Inspect that record before deciding whether to narrow the rule.

[Desktop overview](docs/media/overview.png) | [Mobile overview](docs/media/mobile.png)

**Local installation.** Keep both development services on loopback. Review the [open dependency advisory](SECURITY.md) before installation.

## Problem and objective

A rule can parse correctly while missing relevant activity or flagging approved work. SigmaForge gives students a repeatable way to see that difference without collecting security logs. Compare a candidate rule with an independently labeled scenario, then inspect the exact records behind each score.

## Features and architecture

- Build, validate, search, duplicate and download a local library of 17 experimental rules. The editor distinguishes pySigma acceptance, local support and recorded runs of the current YAML revision.
- Generate 10–1,000 events across 17 seeded scenarios. Import flat synthetic JSON or JSONL. Search paginated evidence and export snapshots as CSV, JSON or [PDF](reports/SigmaForge-verified.pdf).
- Compare event predictions with independent labels or assess an entire dataset as one correlation trial. Review the confusion matrix, false-positive rate, false-negative rate, accuracy, precision, recall and F1.
- Explore eight selected Enterprise techniques, related rules and test results using a local [MITRE ATT&CK](https://attack.mitre.org/) catalog. A tag alone never establishes coverage.

```mermaid
flowchart LR
  UI[React and TypeScript] -->|Loopback JSON| API[FastAPI]
  API --> Parse[Safe YAML and pySigma]
  API --> Lab[Synthetic events and local evaluator]
  API --> DB[(SQLite)]
  DB --> Export[CSV JSON and PDF snapshots]
```

Read the [beginner guide](docs/USER_GUIDE.md), [testing notes](docs/TESTING.md), [security scope](SECURITY.md) and [final audit](docs/FINAL_AUDIT.md). This is a study tool. Use synthetic data only.

## First experiment

1. Start the application and open Rule Builder. Enter “Detect suspicious PowerShell execution.” Choose Generate rule and inspect the YAML. This template looks for a PowerShell process with a Word parent. It never runs a command.
2. Select Validate and then Save rule. In Rule Library find the saved local copy and choose Test rule.
3. Select Generate new logs. Choose Suspicious PowerShell, 10 events, seed 42 and 30% suspicious activity. Generate logs and choose Open lab.
4. Run detection test. Compare the Matched and Unmatched tabs. Three suspicious events and one approved lookalike match. Six normal events stay clear.
5. Inspect the T1059.001 mapping, export the report, or rerun the stored snapshot from Test History. Delete the dataset and its history separately when finished.

For a correlation, try “Detect 4 failed logins within 6 minutes” against Brute-force indicators. For “Detect successful login after repeated failed attempts” use Failures then success with at least four suspicious events. Edit the linked documents directly in YAML. Unsupported phrases return a correction prompt.

## Local data

The React client uses FastAPI, SQLite, PyYAML, pySigma and ReportLab. Biome handles frontend linting. No paid services, AI generation, telemetry or live log collection are required. Keep this development application on a trusted workstation.

Import synthetic data only. Use a JSON array or one object per JSONL line, no larger than 1 MiB or 1,000 records. Each flat record needs a normalized source name and a timezone-aware Timestamp. The following is one example.

```json
[{"id":"demo-1","source":"Windows Security","Timestamp":"2026-01-01T00:00:00Z","EventID":4625,"SourceIp":"192.0.2.10","User":"demo-user","label":false}]
```

Supported source names are Windows Security, Windows process, Windows System, Sysmon, Linux authentication, SSH, Firewall and Network. Use a generator export as a field reference. Missing event labels disable event metrics. Imported correlations lack scenario labels and remain unscored. Historical runs store event and rule snapshots even if you delete the originals.

See [architecture and API](docs/ARCHITECTURE.md) for the evaluation profile, source matching, limitations and endpoint table. See [verification and release notes](docs/FINAL_AUDIT.md) for results and file inventory.

## Prerequisites

Use Python 3.12 with pip and venv, Node.js 24 with npm, and a recent browser. Git is optional for version control. Installation needs access to PyPI and npm. Docker with Compose v2 is an optional alternative. Keep ports 5173 and 8000 free.

## Windows installation

From the project folder in PowerShell, run once on a new machine.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=26.2,<27"
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
```

Double-click **Start-SigmaForge.bat** and keep the console open. It activates the environment, checks dependencies and ports, starts both services and opens [Overview](http://127.0.0.1:5173/) when healthy. Double-click **Stop-SigmaForge.bat** to exit. The stop command only operates on this launcher's children. If the browser does not open, use the Overview link. If the project moves, recreate the virtual environment.

## Linux and macOS installation

From the project folder, install once.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade "pip>=26.2,<27"
.venv/bin/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

Start the API in one terminal.

```sh
cd backend
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal at the project root run `npm --prefix frontend run dev`. Open http://127.0.0.1:5173/ and use Ctrl+C in each terminal to stop.

## Configuration

Defaults work without an environment file. Optionally copy `backend/.env.example` to `backend/.env` and set `SIGMAFORGE_DB` to a writable SQLite file path. Relative paths start in backend. Environment variables take priority. Restart to apply changes. Never store credentials or real logs here. For an unsynced setup choose a directory outside OneDrive.

## Docker

With native services stopped, run `docker compose up --build` from the root. Use the same URLs. Run `docker compose down` to stop. Compose persists its own database in a named volume and uses the default path. Rebuild after source edits. The containers serve a development environment for local use only.

## API

- [Health](http://127.0.0.1:8000/api/v1/health) uses `GET /api/v1/health`. A healthy response has HTTP 200 and the following body.

```json
{"status":"healthy","backend":"connected","database":"connected","version":"1.0.0"}
```

- HTTP 503 means the API answered but the schema read failed. The status becomes `degraded` and database becomes `unavailable`. An unreachable API leaves database and version unknown. Check the launcher output and refresh after recovery.
- [Swagger UI](http://127.0.0.1:8000/docs) uses FastAPI's default external assets. For offline use see [OpenAPI JSON](http://127.0.0.1:8000/openapi.json).
- Missing routes return HTTP 404 with `{"error":{"code":404,"message":"Not Found"}}`.

## Tests and build

Activate the environment with `.venv\Scripts\activate.bat` in Command Prompt or `source .venv/bin/activate` in a POSIX shell. From the project root run the following.

```sh
cd backend
python -m pip check
python -m pytest -q
cd ../frontend
npm test
npm run lint
npm run typecheck
npm run build
```

With both servers stopped, run `npm run test:e2e` from frontend for the optional Edge browser workflow on Windows. See [testing instructions](docs/TESTING.md) for prerequisites. Tests use temporary databases. Vite writes the production bundle to frontend/dist. The local GitHub Actions definition runs equivalent checks when used on GitHub.

## Evaluation and limits

The local evaluator supports exact case-insensitive field comparisons, lists, contains, startswith, endswith, existence, * and ? wildcards, multiple named selections, and/or/not, event_count, value_count and two-step temporal_ordered. It rejects unsupported source adapters, regex and chained modifiers, general aggregation, conversion pipelines and external rule references. The [architecture](docs/ARCHITECTURE.md) defines the exact grammar and scoring formulas.

Single rules count matched labeled positives as TP and matched negatives as FP. Correlations count the dataset once, irrespective of how many events contributed. A missing label suppresses the affected metrics. Undefined rates display an em dash. History stores immutable snapshots independently of the library and datasets.

The service uses restricted browser origins, request limits, parameterized queries, bounded parsing and spreadsheet-safe CSV output. It has no login or multi-user isolation. A transitive DiskCache advisory remains open. See [security notes](SECURITY.md). Keep the SQLite file outside synchronized folders for a fully unsynced setup.

## Project layout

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
|   |-- benchmark.py
|   `-- tests/{test_audit.py,conftest.py,test_api.py,test_rules.py,test_engine.py,test_reports.py}
|-- frontend/
|   |-- .dockerignore
|   |-- Dockerfile
|   |-- biome.json
|   |-- index.html
|   |-- package.json
|   |-- package-lock.json
|   |-- tsconfig.json
|   |-- vite.config.js
|   |-- tests/{browser.cjs,components.test.tsx,format.test.mjs,tsconfig.json}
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
|-- reports/{SigmaForge-example.pdf,SigmaForge-verified.pdf}
|-- LICENSE, SECURITY.md
`-- docs/{ARCHITECTURE.md,BASELINE.md,FINAL_AUDIT.md,TESTING.md,USER_GUIDE.md,THIRD_PARTY.md,MITRE-LICENSE.txt,PHASE-1.md,PHASES-2-4.md}
```

The catalog in `backend/app/services/catalog.py` seeds SQLite once. Rules, synthetic logs and reports directories are reserved for optional local exports. Browser downloads go to your browser’s download location. Future improvements could include more independently reviewed fixtures, server-side pagination for larger libraries and wider script support in PDF output.

## License

Original SigmaForge code is offered under the [MIT License](LICENSE). Dependencies, ATT&CK data and trademarks retain their own terms. See [third-party notices](docs/THIRD_PARTY.md).
