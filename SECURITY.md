# Hosted demo

The root Dockerfile serves a separate single-process application with a bundled UI. Only synthetic data belongs here. Render terminates HTTPS. A random, host-only Secure, HttpOnly, SameSite=Strict cookie identifies each temporary SQLite workspace. Tabs sharing the cookie share data. Anyone holding that cookie can access the session. There are no accounts or confidential storage guarantees.

The process checks the host and write origin, limits changes to 45 per minute per session, and caps workspace creation, concurrency and total request volume. A workspace reaching 12 MiB stops accepting new writes except deletions. The server discards idle sessions on the next non-asset request after 30 minutes. A restart loses access to every session. Use a single worker, no persistent disk and no real credentials or logs. This is a teaching service with shared capacity. The DiskCache advisory below also applies to its dependencies.

# Security policy and local threat model

SigmaForge 1.0.0 is a single-user synthetic detection laboratory. It is intended for a trusted local machine. Never ingest real authentication logs, personal records, secrets, production events or material from a live incident.

## Assets and trust boundaries

The user controls the workstation, Python environment, browser, local database path and launcher. Rule text, imported synthetic records, timestamps, text fields and report content are untrusted. Risks include malformed input, excessive work or disk use, browser-origin confusion, accidental file exposure and spreadsheet interpretation of exported text.

- Bind native services to 127.0.0.1. Compose publishes only loopback ports. Keep Vite and FastAPI off public networks. No login, TLS, process isolation, encryption at rest or per-user authorization is supplied. A process with local access can call the API. Neither CORS nor a confirmation dialog provides authentication.
- API host and origin checks, content-type restrictions, validated JSON models, response headers, redacted internal errors and bounded requests reduce exposure. Logs include methods and response status. Avoid entering sensitive data even for troubleshooting.
- Text files are read by the browser. No upload paths or shell commands are accepted. The application does not run command lines in logs. YAML uses a bounded SafeLoader. Explicit tags, anchors, aliases, merges and duplicate mapping keys are rejected. Limits include 32 KiB, four documents, 12 levels, 800 nodes, 16 selections per detection and 64 comparison values. A restricted condition parser and fixed operators replace code evaluation.
- The outer HTTP body limit is 2,200,000 bytes. JSON and JSONL accept at most 1 MiB and 1,000 flat events with up to 40 fields, short text values and unique record IDs. Use exact source names and timezone-aware timestamps. Imported labels come from the author and are not independently authenticated.
- Bound SQL values, fixed queries and transactional migrations protect stored state. React renders text and ReportLab draws bounded strings. CSV cells are quoted, control characters removed and possible formula values prefixed. Prefer JSON to preserve original text. Do not enable active content when opening exported files.

## Data handling and remaining risk

Each experiment saves a complete dataset and rule copy in SQLite. Removing the source does not remove history. Clear history separately. Deletion does not guarantee forensic erasure. No storage quota or general request rate limiter exists. Inspect free space, stop servers before backups and protect the working directory. OneDrive may synchronize the checkout or database independently. Set SIGMAFORGE_DB to a private, unsynced path if needed. Downloads, browser preferences and test evidence are independent of SQLite.

The [DiskCache advisory](https://osv.dev/vulnerability/PYSEC-2026-2447) remains open for diskcache 5.6.3, required by pySigma. pip-audit listed no fixed release. SigmaForge uses static ATT&CK metadata and does not call pySigma's remote data cache. A regression test blocks cache creation and Requests calls during representative runs. Avoid untrusted cache directories, keep local permissions restrictive and reassess dependency changes. Do not bypass package requirements or enable remote data helpers without review.

A local review and passing tests cannot guarantee that vulnerabilities are absent. No offensive penetration testing or third-party target testing was performed. Review the [testing limits](docs/TESTING.md).

## Reporting

Contact the project owner privately through the channel used to obtain the project. Supply the version, platform, affected action, expected and observed behavior and minimal synthetic reproduction data. Remove personal paths and secrets. Do not publicly post sensitive findings or test against systems belonging to others. No public reporting address or hosted security service is configured.
