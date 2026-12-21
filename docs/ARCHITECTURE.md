# SigmaForge architecture

Version 1.0.0 runs as a modular FastAPI application and a local React client. SQLite is an embedded file. No worker, message broker, paid service or remote detection backend is involved.

 ```mermaid
flowchart TD
  App[React workspace] --> Rules[Builder Validator Library]
  App --> Logs[Logs and Detection Lab]
  App --> Views[Overview History Reports ATT&CK Settings]
  Rules -->|JSON| API[FastAPI /api/v1]
  Logs -->|JSON| API
  Views -->|JSON| API
  API --> Health[Health and schema read]
  API --> Reader[Bounded YAML and local grammar]
  Reader --> Sigma[pySigma collection parser]
  Sigma --> Source[Source adapter check]
  Source --> Engine[Local match and correlation engine]
  API --> Synthetic[Generator or validated JSON]
  Synthetic -->|Events without labels or IDs| Engine
  Synthetic -->|Independent truth| Score[Scoring]
  Engine -->|Predictions| Score
  Score --> Store[(SQLite snapshots)]
  API --> Store
  Store --> Export[ReportLab PDF and CSV or JSON]
  Health --> Store
```

The client shares lists, selected dataset, current draft and notifications through React context. It loads workspace data initially and after mutations or explicit refresh. Navigation uses in-memory state. Health is refreshed independently. The browser sends text, never a local file path. The API uses the rules and lab routers to coordinate synchronous services with per-operation SQLite connections. Validation stops before pySigma when local safety or grammar checks fail. A structurally accepted rule without a usable source adapter has local support disabled.

Run summaries include the SHA-256 of the exact rule text. The library compares this digest against completed tests. Older runs without a digest stay readable but cannot prove a revision match. The evaluator maintains per-group time queues, rolling distinct counts and compact event bit masks. The ID set returned to the client is the union of evidence for qualifying completions.

## Persistence and ownership

The startup lifespan uses idempotent schema creation and SQLite user_version. Older Phase 1 files keep their metadata marker. Migration 2 creates rules and inserts each bundled example after validation. Migration 3 creates datasets and runs. Migration 4 adds an index on rules.modified. A newer unknown schema is refused. The startup transaction rolls back on failure. No existing rules are unconditionally replaced. A deleted example stays deleted. Generate it again from its template if needed.

Every rule has a UUID, title, YAML snapshot, category, severity, validation flag, creation date, modification timestamp, technique list and bundled flag. Only accepted rules can be saved, so the unvalidated count is normally zero. SQLite stores dataset summaries separately from event JSON. Run summaries include ID, time, rule metadata, dataset ID, status, scope, counts, metrics, warnings and duration. Each run also retains full rule and dataset snapshots. History therefore survives rule and dataset deletion. Delete history separately to remove its retained copies. Rejected rule tests are recorded without accuracy metrics. Duration covers evaluation and validation, excluding HTTP and database writes.

Overview aggregates retained backend records in the browser. A second run counts again. Generated log totals exclude imports and deleted datasets. Severity charts count unique contributing events within each completed test. Technique charts count mapped rules. The latest test uses its own evaluation scope. Settings persist browser preferences in localStorage. The local catalog contains technique names, per-technique versions, tactics and short summaries. The UI constructs links to MITRE from those fixed identifiers. No ATT&CK service is contacted during normal use.

## Supported Sigma profile

1. Generation uses anchored, deterministic phrases and structured template inputs. Counts default to three in five minutes. An idea can specify a threshold and an interval. Templates are reviewable proxies. A workstation account event cannot establish authorization, and port 8443 alone cannot establish abuse.
2. A bounded SafeLoader rejects explicit tags, aliases, duplicate or non-string keys, merges, excessive depth and excessive nodes. The local profile checks metadata, source, references, data types, operator names and identifiers. pySigma parses the normalized collection. This process checks structure and compatibility. Effectiveness needs a separate labeled test.
3. A local parser compiles the validated condition into a small expression tree. Names are case-sensitive. Operators are lowercase with precedence not, and, or. Parentheses are allowed. Field-map entries are ANDed. Value lists are ORed. Field names are exact. String comparisons use case folding and integers are compared in decimal text form. Supported operators are exact, contains, startswith, endswith, exists and wildcard * or ?. A missing field fails an ordinary comparison, and exists can test absence. Negation applies to the resulting boolean.
4. A record's source selects a product, service or category mapping from the catalog. All declared components must agree. A known source with no matching records in a dataset produces a warning. Unmapped sources are rejected. The evaluator cannot inspect label or id. Timestamp order is UTC. The input is normalized synthetic data, without native Windows XML, EVTX or SIEM field conversion.
5. Correlations use preceding named documents in a self-contained stream of up to four documents. event_count and value_count support gte thresholds of 2–1000, one to four grouping fields and inclusive sliding windows of 1–9999 seconds, minutes or hours. value_count counts distinct case-folded field values. temporal_ordered accepts two references, the first optionally a completed count. A later event must have a strictly greater timestamp within the second window. The most recent qualifying first result supplies evidence. The two windows are evaluated separately. Missing grouping keys disqualify an event. The result stores completion IDs and the union of contributing event IDs.
6. Unsupported features include regular expressions, escaped wildcard literals, chained modifiers, arbitrary detection keywords, selection lists of maps, quantifiers, legacy aggregation pipes, external references, custom pipelines, other threshold comparisons and arbitrary correlation graphs. The local profile requires a title, UUID, severity and complete rule references. A rule usable in another backend may be rejected here.

## Data and scoring

Scenario labels come from the generator before rule evaluation. Event truth describes suspicious activity, including false-positive challenges from approved actions with similar fields. The normal authentication scenario has no suspicious events even though the successful-login rule deliberately finds normal sign-ins. Compare compatible sources and scenario intent. Mismatched tests are useful for teaching but cannot estimate real-world performance.

For single-event rules, TP and FP are matched positive and negative events. FN and TN are unmatched positive and negative events. For correlations the entire dataset is one binary trial, positive if the intended scenario occurred. Generated brute-force, spraying and SSH scenarios need at least three suspicious records, and the ordered example needs four. These labels stay fixed even for a modified threshold. One trial cannot establish reliable population rates. Imported event labels are optional booleans. A missing label anywhere disables event metrics. Imports have no independent scenario label, so correlation metrics remain unavailable.

| Measure | Calculation |
| --- | --- |
| Accuracy | (TP + TN) / all cases |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1 | 2 × precision × recall / (precision + recall) |
| False-positive rate | FP / (FP + TN) |
| False-negative rate | FN / (FN + TP) |

Undefined metrics use JSON null and an em dash in the UI. F1 requires both component rates and a nonzero sum.

## Trust boundaries

Native servers bind IPv4 loopback. The API restricts hosts, CORS origins and write origins. The launcher retains its own child handles. Compose publishes only loopback ports and keeps an independent SQLite volume. Use a trusted machine. Local clients can access the API without authentication.

The backend enforces a 2,200,000-byte request cap, 32 KiB rule cap, 12 YAML levels, 800 nodes and bounded conditions. Import accepts up to 1 MiB, 1,000 flat events and 40 fields per event. Files are read as text in the browser. The API accepts no arbitrary filesystem paths. SQL values are bound parameters. React renders user input as text. CSV cells are quoted and formula prefixes neutralized. PDF uses drawing primitives with bounded text. Full Unicode and long values are preserved in JSON. The compact PDF wraps long titles, shortens long fields and substitutes unsupported characters. No command lines are executed.

## API reference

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
