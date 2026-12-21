# Testing SigmaForge 1.0.0

Verified on Windows on 13 December 2026 using Python 3.12.10, Node 24.19.0, npm 11.17.0, pytest 9.2.0, React 19.3.1, Vite 7.3.8, TypeScript 5.9.3, Biome 2.6.11 and Playwright Core 1.66.0 with headless Edge.

## Reproduce

Install as described in the [README](../README.md). Stop the launcher before the browser test. In Command Prompt activate .venv with `.venv\Scripts\activate.bat`. On Linux or macOS use `source .venv/bin/activate`. From the root run the following.

```sh
cd backend
python -m pip check
python -m pytest -q
python benchmark.py
cd ../frontend
npm test
npm run lint
npm run typecheck
npm run build
npm run test:e2e
```

The browser runner owns temporary Uvicorn and Vite processes on ports 8000 and 5173, creates a separate SQLite file and prints the temporary evidence folder. It runs destructive history checks only in that temporary workspace. It uses installed Edge on Windows. On other systems provide a Playwright-compatible Chromium installation, or set CHROME_CHANNEL to chrome or msedge for an installed browser. Playwright Core does not bundle a browser. Tests do not require a hosted service.

## Results

- 85 pytest cases, five Node tests including three rendered React component checks, one Playwright workflow. All passed. No skipped tests. Biome lint, TypeScript and production compilation passed.
- The browser generated a rule from an idea, validated, downloaded, saved and updated it, selected it in the library, generated seeded synthetic data, checked matched and unmatched counts and inspected event evidence. It verified the technique page, exported CSV, JSON and PDF, inspected and reran history, imported both dataset formats and YAML, duplicated and deleted a rule, edited preferences and cleared test history.
- All ten pages passed the document-width check at 360, 390, 768, 1024 and 1440 pixels. No console errors, failed assertions or unexpected HTTP errors were recorded in the successful workflow. This is not a full accessibility certification.
- Unit tests include missing fields, boolean precedence, wildcards, source restrictions, invalid metadata, Unicode handling, duplicate IDs, out-of-order timezone offsets and window expiry. Security regressions cover bounded YAML, duplicate keys, restricted request origins and sizes, literal text, error redaction, spreadsheet-safe CSV and blocked network/cache use in representative evaluations. Transaction tests cover rollback, initialization, restart, hash changes and snapshot retention.

## Scoring checks

An independent fixture in test_audit.py supplies five hand-labeled records without calling the generator. Predicted IDs a and c give TP 1, FP 1, TN 2, FN 1. Accuracy is 60%, precision and recall 50%, F1 50%, FPR 1/3 and FNR 1/2. A separate truth vector checks perfect, all-normal, all-suspicious and inverted predictions. Empty or missing truth disables scoring.

Accuracy = (TP + TN) / N. Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = 2 × precision × recall / (precision + recall). FPR = FP / (FP + TN). FNR = FN / (FN + TP). A zero denominator gives null. F1 also requires both component rates to be defined.

The generator sets independent labels before matching. Ordinary rules score events. Correlations score a dataset as one trial against the scenario label. Imported correlations have no scenario label. One positive trial is insufficient to estimate a population rate. The 10-event PowerShell fixture yields 3 TP, 1 FP, 6 TN and 0 FN. The 100-event example yields 30 TP, 1 FP, 69 TN and 0 FN. Run both with seed 42 and 30% suspicious activity. The same one benign lookalike affects the smaller batch more.

## Reproducible measurements

Run `python benchmark.py` from backend with the project environment active. Windows, CPython 3.12.10, process wall clock, synthetic seed 42. Each cell shows median **generation / evaluation** milliseconds across five trials after one warm-up. Evaluation includes safe parsing, pySigma, sorting, matching and scoring. It excludes serialization, persistence and browser work. PowerShell uses 30% suspicious events. Count fixtures use 100% to exercise overlapping windows.

| Events | PowerShell | Repeated failures | Distinct accounts |
|---:|---:|---:|---:|
| 100 | 2.25 / 17.37 | 2.04 / 30.83 | 1.98 / 31.57 |
| 500 | 12.01 / 26.33 | 12.32 / 40.06 | 10.59 / 43.64 |
| 1,000 | 23.36 / 36.08 | 21.62 / 65.31 | 21.24 / 54.44 |

Matches for these sizes were 31, 151 and 301 PowerShell records. Both correlation fixtures included all input events. Fresh temporary database and TestClient startup was 725.88 ms once. In-process GET medians were 29.96 ms for health, 24.74 ms for 17 rules, 24.48 ms for empty datasets and 20.99 ms for empty history.

The [baseline](BASELINE.md) differed across workloads. At 1,000 events PowerShell fell from 50.20 to 36.08 ms, but both counts and generation were slower. During concurrent browser work, the 1,000-event spraying run reached a 196.30 ms median. The host was shared. Do not infer a universal speedup or production latency. The code removes a redundant YAML pass, avoids copying a set at each count threshold, indexes modification order and removes five requests per ordinary page change.

## Scope

See [the final audit](FINAL_AUDIT.md) for dependency warnings and verification gaps. To reproduce static checks, use a separate tooling environment with Bandit, pip-audit and Ruff. Run `bandit -r backend/app scripts`, `ruff check --isolated --select E4,E7,E9,F,I,B backend scripts`, `pip-audit --path .venv/Lib/site-packages` on Windows and `npm --prefix frontend audit`. Advisory checks require network access. Report unique advisory IDs and assess reachability separately.

## Hosted demo verification

The separate Render entry point uses the root Dockerfile with VITE_DEMO=1, one Uvicorn worker and the public Render hostname. Deploy manually from main after CI passes. The health endpoint is /api/v1/health. The local app and Compose keep their development settings.

The updated backend suite passed 87 cases, including cookie isolation, workspace expiry, origin checks and rate budgeting. Five frontend tests passed. The live Edge workflow on https://sigmaforge.onrender.com/ used a new browser context, synthetic fixtures and the same UI steps as the local browser test. It checked ten pages at five widths, validated imports and downloaded reports. The ten-event exercise produced three true positives, one false positive, six true negatives and no misses. No load or uptime guarantees are implied.
