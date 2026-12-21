# SigmaForge v1.0.0 • Final local audit

13 December 2026 • **READY WITH KNOWN LIMITATIONS**

The Windows portfolio workflow is functional. A transitive dependency advisory remains open. This assessment covers a single-user learning environment with synthetic records. It provides no production certification. Cost was ₹0. No remote repository, upload of project files, release, tag or deployment was made. Public package indexes and advisory services were used for dependencies. MITRE sources were used to verify the local catalog and license.

## Scope and status

| Work | Result |
|---|---|
| Phase 5 | Defensive review, hardening, regression suites, benchmarks, UI and export checks completed. Remaining risk documented below. |
| Phase 6 | Local version alignment, code review, documentation, licensing, Windows launcher verification and release checks completed. |
| Release decision | Suitable for a local synthetic-data demonstration. Keep restricted to a trusted workstation. |

The [initial assessment](BASELINE.md) records the pre-edit state. Version 0.4.0 passed 71 backend and two frontend tests. No baseline build failure was observed. Original issues included inadequate distinction between parsing, compatibility and testing, repeated network calls, redundant YAML work, a shallow health probe, and a generic MIME type for browser downloads.

## Findings and changes

| Area | Evidence and resolution |
|---|---|
| Error handling | Early rejections bypassed common response headers. Origin, media-type and size failures now get those headers and a numeric error code. Invalid timestamps and dates use correction messages instead of reflecting those input values. |
| Rule support | A source with no adapter could pass. A bounded profile now precedes pySigma and a source compatibility check follows it. Responses separate not checked, rejected or accepted structure from local execution support. Library tests use a digest of the exact YAML, avoiding attribution to an edited revision. |
| Engine | Removed a redundant YAML read. Added literal string fast paths, precomputed compatible sources, duplicate ID checks, UTC sorting, indexed evidence masks and rolling distinct counts. Tests check inclusive windows, strict ordering, case folding, missing fields and the expiry of repeated distinct values. |
| Database | Added migration 4, a descending modification index and a guard against future schemas. Health checks required tables as well as the metadata row. On the original file, schema 3 became 4. Ordered row digests for every table were identical before and after. Integrity was ok both times. Data retained 17 rules, zero datasets, zero runs and one metadata entry. Temporary fixtures verified rollback, uniqueness, restart and independent snapshots after source deletion. |
| Frontend | Removed five requests per ordinary navigation, retained refresh after mutations, memoized the illustration and search index, added seed checks and improved file focus, stale-result handling and text wrapping. Browser downloads now specify YAML, JSON or JSONL types. |
| Reports | Inspected the original example and preserved it. Wrapped long titles, included a MITRE source line and added guidance for unavailable metrics. Rendered the new [verified example](../reports/SigmaForge-verified.pdf) and a separate 160-character accented-title layout fixture without scores. Both fitted one A4 page. Western font limitations remain. |
| Launcher | Added interpreter and package checks, Node 24 minimum, clearer path errors, browser fallback text and strict child tracking. A controlled conflict on port 8000 was refused. Duplicate start was refused. Start waited for the loopback API and UI. Stop closed both ports. No process-name or port-based termination is used. |

No confirmed SQL or command execution, arbitrary file reads via the import API, unsafe YAML object construction, or stored markup execution was observed from the reviewed paths. This is a defensive code review with controlled fixtures. It is not an exploit assessment. Inputs remain untrusted. See [SECURITY.md](../SECURITY.md) for limits, handling and reporting.

## Dependency and static checks

- npm audit reported zero findings before and after adding the test tools. npm's install-script advisory for esbuild did not prevent successful builds. pip check reported no broken requirements.
- Initial pip-audit output listed duplicate advisory rows. Deduplication gave six pip advisories and one DiskCache advisory. The in-place pip updater hit a Windows file permission problem. Staging the new package and retaining the previous copy under .run resolved it. pip 26.3.1 replaced 25.0.1 in the project environment. The recheck reported only [PYSEC-2026-2447](https://osv.dev/vulnerability/PYSEC-2026-2447) twice for diskcache 5.6.3, one unique advisory with no fix version listed.
- pySigma 1.5.1 requires DiskCache. SigmaForge uses its own local ATT&CK table. No remote pySigma data helpers are required. A test forbids DiskCache initialization and Requests network access during three representative evaluations. This limits demonstrated exposure without proving the dependency harmless. Monitor upstream releases and rerun the audit before distributing.
- Bandit reported four low-severity warnings. B311 concerns reproducible synthetic randomness. B404 and two B603 results concern the launcher import and fixed argument lists. No user-supplied command text is passed to a shell. No medium or high result was reported. A limited source scan found no apparent embedded credentials.
- Ruff passed isolated E4, E7, E9, F, I and B checks for backend and launcher. A broader ambient profile also suggested dictionary and set style rewrites. They are style recommendations, not confirmed security flaws. Biome is the configured frontend linter. ESLint was not added in parallel.

## Final verification

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| pytest | 85 | 0 | 0 |
| Node utilities and React components | 5 | 0 | 0 |
| Playwright end-to-end workflow | 1 | 0 | 0 |
| Total | 91 | 0 | 0 |

Repeated runs, screenshots, the benchmark and separate API checks are excluded from this count. The first component run failed three tests because JSX lacked a React binding. The initial browser run was interrupted by a Vite configuration reload. Those issues were corrected and the suites rerun. The browser runner also waits for child exits. The separate contract check initially attempted to parse a bodyless 204 response. With that harness correction it exercised all 24 OpenAPI operations across 16 paths successfully in a temporary database.

The final frontend passed lint, TypeScript and Vite production build. Vite transformed 1,749 modules in 27.00 seconds. JavaScript was 263.17 kB, 82.41 kB gzip, compared with 82.03 kB gzip at baseline. CSS was 10.19 kB, 3.31 kB gzip.

Edge tested Overview, Rule Builder, Rule Validator, Rule Library, Synthetic Logs, Detection Lab, MITRE ATT&CK, Reports, Test History and Settings at 360, 390, 768, 1024 and 1440 pixels. The successful workflow recorded no unexpected HTTP or console errors and no document overflow. Rule creation through validation, save, data generation, detection, matrix, mapping, exports, rerun and history cleanup passed. Verified YAML, JSON and JSONL round trips, CSV row counts and formula handling, JSON results and PDF structure. The in-process tests check server attachment headers.

### Detection accuracy

The [testing notes](TESTING.md) include independent labels, formulas, normal, suspicious, perfect, inverted, empty and zero-denominator cases. In the browser test the expected and observed values were identical.

| Seed 42, 30% suspicious | Ten-event UI run | 100-event report |
|---|---:|---:|
| TP / FP / TN / FN | 3 / 1 / 6 / 0 | 30 / 1 / 69 / 0 |
| Accuracy | 90% | 99% |
| Precision | 75% | 96.77% |
| Recall | 100% | 100% |
| F1 | 85.71% | 98.36% |
| False-positive rate | 14.29% | 1.43% |
| False-negative rate | 0% | 0% |

The larger fixture contains the same single benign lookalike. The percentage change reflects the dataset composition. It is not evidence of better real-world accuracy. Correlations evaluate the whole dataset once. Absent independent labels suppress scoring.

## Reproducible measurements

Run `python benchmark.py` from backend with the project environment active. Windows, CPython 3.12.10, process wall clock, synthetic seed 42. Each cell shows median **generation / evaluation** milliseconds across five trials after one warm-up. Evaluation includes safe parsing, pySigma, sorting, matching and scoring. It excludes serialization, persistence and browser work. PowerShell uses 30% suspicious events. Count fixtures use 100% to exercise overlapping windows.

| Events | PowerShell | Repeated failures | Distinct accounts |
|---:|---:|---:|---:|
| 100 | 2.25 / 17.37 | 2.04 / 30.83 | 1.98 / 31.57 |
| 500 | 12.01 / 26.33 | 12.32 / 40.06 | 10.59 / 43.64 |
| 1,000 | 23.36 / 36.08 | 21.62 / 65.31 | 21.24 / 54.44 |

Matches for these sizes were 31, 151 and 301 PowerShell records. Both correlation fixtures included all input events. Fresh temporary database and TestClient startup was 725.88 ms once. In-process GET medians were 29.96 ms for health, 24.74 ms for 17 rules, 24.48 ms for empty datasets and 20.99 ms for empty history.

The [baseline](BASELINE.md) differed across workloads. At 1,000 events PowerShell fell from 50.20 to 36.08 ms, but both counts and generation were slower. During concurrent browser work, the 1,000-event spraying run reached a 196.30 ms median. The host was shared. Do not infer a universal speedup or production latency. The code removes a redundant YAML pass, avoids copying a set at each count threshold, indexes modification order and removes five requests per ordinary page change.

## Detection scope

All 17 bundled entries passed pySigma parsing and local checks. Thirteen ordinary examples cover failed and successful Windows login, Office-parent and encoded PowerShell, workstation account creation, administrator group changes, event log clearing, task creation, temporary-directory processes, outbound traffic, service installation, sensitive file access and SSH failure. Four correlation bundles cover repeated Windows failures, repeated SSH failures, distinct-account spraying and failures followed by success.

The local profile supports case-insensitive exact fields, lists, wildcards, contains, startswith, endswith, exists, named selections and grouped and/or/not conditions. It supports event_count and value_count with gte, and limited temporal_ordered pairs. Regex, escaped wildcard literals, arbitrary keywords, chained modifiers, map-list selections, quantifiers, external references, legacy aggregation pipes and general correlation or conversion pipelines are outside this profile. [Architecture and API](ARCHITECTURE.md) describes the supported grammar, exact limits and source adapters.

The 17 available scenarios are normal sign-ins, brute-force indicators, failures then success, password spraying, suspicious PowerShell, encoded PowerShell, account creation, administrator changes, log clearing, task creation, unusual process activity, outbound traffic, SSH failures, Linux authentication, firewall activity, service installation and sensitive file access. Synthetic sizes range from 10 to 1,000. The Linux and firewall scenarios require custom rules.

Eight Enterprise technique IDs, names, versions and tactics were checked against the official links in the [mapping table](PHASES-2-4.md). T1685.005 is current for Windows log clearing and T1070.001 is a legacy alias. A rule association or completed test never implies comprehensive coverage.

## Project organization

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


The [README](../README.md), [architecture](ARCHITECTURE.md), [user guide](USER_GUIDE.md), [testing guide](TESTING.md), [security policy](../SECURITY.md), [notices](THIRD_PARTY.md), [license](../LICENSE), [baseline](BASELINE.md) and this report describe the release. MIT was selected for original code. Third-party licenses remain separate. Historical reports describe older versions. Dependencies, build output, caches, data and .run are local generated state. Do not distribute those directories. No existing user data or historical reports were deleted.

## Startup and remaining work

1. Open the SigmaForge folder and double-click Start-SigmaForge.bat. Keep the console open. Installation for another machine is in the README.
2. Open [Overview](http://127.0.0.1:5173/), [health](http://127.0.0.1:8000/api/v1/health), [Swagger](http://127.0.0.1:8000/docs) or [OpenAPI](http://127.0.0.1:8000/openapi.json).
3. Double-click Stop-SigmaForge.bat to end the launcher session.

- [x] Native Windows API, client, SQLite, launchers, export and browser workflows verified. Tests used temporary records, including paths containing spaces. The launcher path test used an intermediate directory containing spaces, not a relocated virtual environment.
- [x] Release version 1.0.0 aligned in API and npm manifests. No release or tag was created.
- [x] Static Compose structure and loopback port declarations checked. Docker was unavailable, so images and Compose operation are unverified.
- [ ] Recheck the outstanding DiskCache advisory when upstream publishes a compatible update.
- [ ] Verify Linux and macOS startup, fresh installations and hosted CI separately. The test runner used direct Uvicorn and Vite commands on Windows. Automatic system browser opening was suppressed, and clipboard behavior and every possible button state were not independently tested.
- [ ] For future work, add a documented retention policy, server-side list pagination, broader font support and more independent detection fixtures. Keep the application on a trusted machine and use synthetic data only.

No blocking defect was observed in the tested workflow. This decision is limited to the recorded local checks.
