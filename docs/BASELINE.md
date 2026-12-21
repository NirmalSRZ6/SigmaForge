# Baseline • 13 December 2026 • v0.4.0

Before source edits, inspected the 60 project files, local browser verifier, installed dependencies, database schema and existing one-page PDF. The working directory has no Git checkout. User records must remain separate from benchmarks and browser tests.

- 71 backend tests passed in 29.82 s. Two frontend tests, Biome lint, tsc and Vite build passed. JS 262.23 kB / 82.03 kB gzip. npm audit reported zero findings. Ambient Ruff reported 27 diagnostics (20 collection style, three UTC, two split literals and two broad exception boundaries).
- Structural parsing and local compatibility share one flag. Unknown log sources can pass despite no matching source adapter. A previous test is not tied to the current rule revision in the UI.
- The engine parses YAML twice and duplicates count windows in memory. The API health check only reads the legacy metadata row. Some early HTTP errors bypass headers. Malformed timestamp exceptions can echo supplied text. Field validation and labeling are independent but duplicate imported IDs and threshold boundaries need more regression coverage.
- Every page change fetches five collections. The rule editor, report selection and lab can retain state across navigation. Client-side downloads use a generic binary content type. The PDF is readable but truncates long titles and leaves unused space when labels are absent. No committed browser or component suite.
- Existing project uses localhost, bound SQL, SafeLoader limits, quoted CSV and text rendering. These observations do not establish absence of vulnerabilities.

Baseline measurements in milliseconds, Windows Python 3.12.10. Median of five after one warm-up, seed 42. PowerShell 30% suspicious, brute and spray 100%. Columns show generation / evaluation. First startup on a temporary database 607.61 ms. In-process GET health 23.20, rules 25.93, datasets 20.22, history 21.25. Shared host load varies.

| Events | PowerShell | Brute | Spray |
|---|---|---|---|
|100|2.53 / 39.01|2.75 / 47.17|1.68 / 45.58|
|500|11.05 / 68.49|11.26 / 54.49|9.92 / 51.97|
|1000|13.93 / 50.20|6.63 / 27.04|8.53 / 26.02|
