import { Exports } from "./common";
import { pct, partition } from "./format";
import { useState, useMemo } from "react";
import {
  api,
  Badge,
  download,
  Pages,
  Select,
  useSpace,
  type Data,
  type Result,
  type Metrics,
  type EventRow,
} from "./common";

const labels: Record<string, string> = {
  accuracy: "Accuracy · all correct classifications",
  precision: "Precision · flagged cases that were positive",
  recall: "Recall · positives found",
  f1: "F1 · harmonic mean of precision and recall",
  fpr: "False-positive rate · negatives flagged",
  fnr: "False-negative rate · positives missed",
};
export function Matrix({ metrics: m }: { metrics: Metrics | null }) {
  if (!m) return <p className="empty">Metrics unavailable without independent labels for this scope.</p>;
  return (
    <div className="stack">
      <table className="matrix">
        <caption>Confusion matrix</caption>
        <thead>
          <tr>
            <th>Ground truth</th>
            <th>Matched</th>
            <th>Missed / clear</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>Positive</th>
            <td className="good">TP {m.tp}</td>
            <td className="bad">FN {m.fn}</td>
          </tr>
          <tr>
            <th>Negative</th>
            <td className="bad">FP {m.fp}</td>
            <td className="good">TN {m.tn}</td>
          </tr>
        </tbody>
      </table>
      {Object.entries(labels).map(([k, label]) => (
        <div key={k}>
          <b>{pct(m[k])}</b> <small>{label}</small>
        </div>
      ))}
      <small>
        — means a zero denominator. F1 requires defined precision and recall with a nonzero sum.
      </small>
    </div>
  );
}
function EventTable({ rows, fields = [] }: { rows: EventRow[]; fields?: string[] }) {
  const [q, search] = useState("");
  const [page, setPage] = useState(0);
  const [open, expand] = useState("");
  const searchIndex = useMemo(() => rows.map((row) => JSON.stringify(row).toLowerCase()), [rows]);
  const matches = q ? rows.filter((_, i) => searchIndex[i].includes(q.toLowerCase())) : rows;
  const start = page * 10 < matches.length ? page * 10 : 0;
  return (
    <div className="stack">
      <label>
        Search {rows.length} events
        <input
          type="search"
          value={q}
          onChange={(e) => {
            search(e.target.value);
            setPage(0);
          }}
        />
      </label>
      {!matches.length ? (
        <p className="empty">No events in this view.</p>
      ) : (
        <table className="events">
          <caption>Select an ID to review the full event.</caption>
          <thead>
            <tr>
              <th>Event</th>
              <th>Time and source</th>
              <th>Truth</th>
            </tr>
          </thead>
          {matches.slice(start, start + 10).map((row) => (
            <tbody key={row.id}>
              <tr>
                <td>
                  <button
                    type="button"
                    aria-expanded={open === row.id}
                    onClick={() => expand(open === row.id ? "" : row.id)}
                  >
                    {row.id}
                  </button>
                </td>
                <td>
                  <time dateTime={row.Timestamp}>{row.Timestamp}</time>
                  <br />
                  {row.source}
                </td>
                <td>{row.label == null ? "Unlabeled" : row.label ? "Suspicious" : "Normal"}</td>
              </tr>
              {!!fields.length && (
                <tr>
                  <td colSpan={3}>
                    <small>{fields.map((f) => `${f}=${String(row[f] ?? "missing")}`).join(" · ")}</small>
                  </td>
                </tr>
              )}
              {open === row.id && (
                <tr>
                  <td colSpan={3}>
                    <pre>{JSON.stringify(row, null, 2)}</pre>
                  </td>
                </tr>
              )}
            </tbody>
          ))}
        </table>
      )}
      {matches.length > 10 && (
        <footer>
          <button type="button" disabled={!start} onClick={() => setPage(start / 10 - 1)}>
            Previous
          </button>
          {start + 1}–{Math.min(start + 10, matches.length)} of {matches.length}
          <button
            type="button"
            disabled={start + 10 >= matches.length}
            onClick={() => setPage(start / 10 + 1)}
          >
            Next
          </button>
        </footer>
      )}
    </div>
  );
}
function Picker({ pick }: { pick: (v: string) => void }) {
  const { datasets, selected } = useSpace();
  return (
    <Select
      label="Dataset"
      options={Object.fromEntries(
        datasets.map((d) => [d.id, `${d.title} · ${d.quantity} · ${d.id.slice(0, 6)}`]),
      )}
      value={selected}
      change={pick}
      empty="Choose synthetic events"
    />
  );
}
function Importer({ accept }: { accept: (v: Data) => void }) {
  const { run, reload } = useSpace();
  return (
    <label className="file">
      Import JSON / JSONL
      <input
        type="file"
        accept=".json,.jsonl"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file)
            void run(async () => {
              if (file.size > 1048576) throw Error("File exceeds 1 MiB");
              if (
                !confirm("Confirm this file contains synthetic records only. A copy is stored in this workspace.")
              )
                return;
              accept(await api<Data>("/datasets/import", { text: await file.text() }));
              await reload();
            });
        }}
      />
    </label>
  );
}
export function Logs() {
  const { scenarios, catalog, run, busy, choose, reload, go, selected } = useSpace();
  const [key, set] = useState("powershell");
  const [quantity, qty] = useState(localStorage.getItem("quantity") || "50");
  const [seed, seeded] = useState("42");
  const [ratio, adjust] = useState("30");
  const [data, view] = useState<Data>();
  const accept = (v: Data) => {
    choose(v.id);
    view(v);
  };
  const validSeed = /^\d{1,10}$/.test(seed) && Number(seed) <= 2147483647;
  const source = scenarios[key]?.[1];
  const list = Object.entries(scenarios);
  function open(v: string) {
    choose(v);
    view(undefined);
    if (v) void run(async () => accept(await api<Data>(`/datasets/${v}`)));
  }
  return (
    <div className="split">
      <div className="panel stack">
        <h2>Synthetic generator</h2>
        <Select
          label="Log source"
          options={[...new Set(list.map(([, s]) => s[1]))]}
          value={source || ""}
          change={(v) => set(list.find(([, s]) => s[1] === v)?.[0] || key)}
        />
        <Select
          label="Scenario"
          options={Object.fromEntries(list.map(([k, s]) => [k, s[0]]))}
          value={key}
          change={set}
        />
        <p>
          {scenarios[key]?.[2]} {scenarios[key]?.[4]}
        </p>
        <small>
          Suggested template · {catalog.templates[scenarios[key]?.[3]] || "Custom rule required"}
        </small>
        <div className="pair">
          <Select
            label="Quantity"
            options={["10", "50", "100", "500", "1000"]}
            value={quantity}
            change={qty}
          />
          <label>
            Random seed
            <input
              type="number"
              max="2147483647"
              aria-invalid={!validSeed}
              min="0"
              value={seed}
              onChange={(e) => seeded(e.target.value)}
            />
          </label>
        </div>
        {!validSeed && (
          <small role="alert" className="bad">
            Use a whole seed from 0 to 2147483647.
          </small>
        )}
        <label>
          Suspicious activity · {key === "normal" ? 0 : ratio}%
          <input
            type="range"
            min="0"
            max="100"
            disabled={key === "normal"}
            value={key === "normal" ? 0 : ratio}
            onChange={(e) => adjust(e.target.value)}
          />
        </label>
        <button
          type="button"
          className="primary"
          disabled={busy || !validSeed || !source}
          onClick={() =>
            run(async () => {
              accept(
                await api<Data>("/datasets", {
                  scenario: key,
                  seed: +seed,
                  quantity: +quantity,
                  suspicious: key === "normal" ? 0 : +ratio,
                }),
              );
              await reload();
            })
          }
        >
          Generate logs
        </button>
        <Picker pick={open} />
        <div className="actions">
          <button type="button" disabled={!selected} onClick={() => open(selected)}>
            Load dataset
          </button>
          <Importer accept={accept} />
        </div>
        <small>
          Only synthetic JSON arrays or JSONL · up to 1 MiB and 1,000 flat events. Include source and
          Timestamp with time zone. Optional boolean label.
        </small>
      </div>
      <div className="panel stack">
        {data ? (
          <>
            <h2>{data.title}</h2>
            <p>{data.description}</p>
            <small>
              {data.quantity} synthetic events · {data.positives ?? "Unknown"} suspicious · scenario
              truth {data.truth == null ? "unavailable" : data.truth ? "positive" : "negative"}
            </small>
            <div className="actions">
              <button
                type="button"
                onClick={() => download(JSON.stringify(data.events), "synthetic.json")}
              >
                JSON
              </button>
              <button
                type="button"
                onClick={() =>
                  download(data.events.map((e) => JSON.stringify(e)).join("\n"), "synthetic.jsonl")
                }
              >
                JSONL
              </button>
              <button type="button" onClick={() => go("Detection Lab")}>
                Open lab
              </button>
              <button
                type="button"
                className="bad"
                onClick={() => {
                  if (confirm("Delete this dataset? Test snapshots remain in history."))
                    void run(async () => {
                      await api(`/datasets/${data.id}`, undefined, "DELETE");
                      choose("");
                      view(undefined);
                      await reload();
                    });
                }}
              >
                Delete
              </button>
            </div>
            <EventTable rows={data.events} />
          </>
        ) : (
          <p className="empty">Generate or load a dataset to inspect its events.</p>
        )}
      </div>
    </div>
  );
}
export function Results({ result: r }: { result: Result }) {
  const [hit, filter] = useState(true);

  return (
    <div className="stack">
      <div className="panel stack">
        <h2>
          Saved result · {r.rule.title} <Badge value={r.rule.level} />
        </h2>
        <p>
          {r.datasetTitle} · {r.matched} of {r.evaluated} events matched · {r.duration} ms · {r.scope}{" "}
          scope
        </p>
        <small>
          {new Date(r.created).toLocaleString()} · {r.rule.tags.join(", ")}
        </small>
        {r.explanation.map((m) => (
          <p key={m}>{m}</p>
        ))}
        {r.scope === "scenario" && (
          <small>
            One dataset = one prediction. Matched events are unique contributors. Window completions:{" "}
            {r.correlations.join(", ") || "none"}.
          </small>
        )}
        {r.warnings.map((m) => (
          <p key={m} className="bad">
            {m}
          </p>
        ))}
        {r.status === "completed" && <Exports id={r.id} />}
        <details>
          <summary>Rule snapshot and field criteria</summary>
          <pre>{r.yaml}</pre>
        </details>
      </div>
      {r.status === "completed" && (
        <div className="split">
          <div className="panel stack">
            <Matrix metrics={r.metrics} />
          </div>
          <div className="panel stack">
            <div className="actions">
              {[true, false].map((flag) => (
                <button
                  type="button"
                  key={String(flag)}
                  className={flag === hit ? "primary" : ""}
                  onClick={() => filter(flag)}
                >
                  {flag ? "Matched" : "Unmatched"}
                </button>
              ))}
            </div>
            <EventTable
              key={String(hit)}
              rows={partition(r.ids, r.dataset.events, hit)}
              fields={r.fields}
            />
          </div>
        </div>
      )}
    </div>
  );
}
export function Lab() {
  const { rules, run, draft, edit, go, busy, choose, selected, show, report, reload } = useSpace();
  return (
    <div className="stack">
      <div className="split">
        <div className="panel stack">
          <Select
            label="Saved rule"
            value={draft.id || ""}
            empty="Custom YAML"
            options={Object.fromEntries(rules.map((r) => [r.id, r.title]))}
            change={(v) => edit(rules.find((r) => r.id === v) || { yaml: "" })}
          />
          <label>
            Rule YAML
            <textarea
              aria-label="Lab rule YAML"
              maxLength={32768}
              className="code"
              rows={8}
              value={draft.yaml}
              onChange={(e) => edit({ yaml: e.target.value })}
            />
          </label>
          <button type="button" onClick={() => go("Rule Validator")}>
            Review supported features
          </button>
        </div>
        <div className="panel stack">
          <Picker
            pick={(v) => {
              show(undefined);
              choose(v);
            }}
          />
          <div className="actions">
            <button type="button" onClick={() => go("Synthetic Logs")}>
              Generate new logs
            </button>
            <Importer accept={(v) => choose(v.id)} />
          </div>
          <p>
            Use synthetic records only. Each run saves the rule, events and results to workspace history.
          </p>
          <button
            type="button"
            className="primary"
            disabled={busy || !draft.yaml || !selected}
            onClick={() =>
              run(async () => {
                show(undefined);
                try {
                  show(await api<Result>("/runs", { yaml: draft.yaml, dataset: selected }));
                } finally {
                  await reload();
                }
              })
            }
          >
            {busy ? "Working…" : "Run detection test"}
          </button>
        </div>
      </div>
      {report ? (
        <Results key={report.id} result={report} />
      ) : (
        <p className="empty">Select a rule and dataset to run your first comparison.</p>
      )}
    </div>
  );
}
export function History() {
  const { history, run, reload, show, go } = useSpace();
  const [query, set] = useState("");
  return (
    <div className="panel stack">
      <label>
        Filter by title, dataset, date, status or scope
        <input type="search" value={query} onChange={(e) => set(e.target.value)} />
      </label>
      <Pages
        items={history.filter((r) =>
          [r.rule.title, r.datasetTitle, r.created, r.scope, r.status]
            .join(" ")
            .toLowerCase()
            .includes(query.toLowerCase()),
        )}
        render={(r) => (
          <div key={r.id} className="entry">
            <b>
              {r.rule.title} · {r.datasetTitle}
            </b>
            <small>
              {new Date(r.created).toLocaleString()} · {r.status} · {r.scope} · {r.matched}/{r.evaluated}{" "}
              matched · {r.duration} ms
            </small>
            <div className="actions">
              <button
                type="button"
                onClick={() =>
                  run(async () => {
                    show(await api<Result>(`/runs/${r.id}`));
                    go("Detection Lab");
                  })
                }
              >
                View
              </button>
              {r.status === "completed" && (
                <button
                  type="button"
                  onClick={() =>
                    run(async () => {
                      show(await api<Result>(`/runs/${r.id}/rerun`, {}));
                      await reload();
                      go("Detection Lab");
                    })
                  }
                >
                  Rerun
                </button>
              )}
              <button
                type="button"
                className="bad"
                onClick={() => {
                  if (confirm("Delete this test snapshot?"))
                    void run(async () => {
                      await api(`/runs/${r.id}`, undefined, "DELETE");
                      show(undefined);
                      await reload();
                    });
                }}
              >
                Delete
              </button>
            </div>
          </div>
        )}
      />
    </div>
  );
}
