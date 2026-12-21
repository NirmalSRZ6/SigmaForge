import { useState } from "react";
import { ArrowRight, RefreshCw } from "lucide-react";
import { api, Exports, levels, Pages, Select, useSpace, type Result } from "./common";
import { pct } from "./format";
import { Matrix } from "./Lab";
import Health from "./Health";
import Terrain from "./Terrain";

function Chart({ title, rows }: { title: string; rows: [string, number][] }) {
  const max = Math.max(...rows.map((r) => r[1]), 0);
  return (
    <div className="panel stack">
      <h2>{title}</h2>
      {max ? (
        rows.map(([k, v]) => (
          <div className="stat" key={k}>
            <small>{k}</small>
            <span>
              <i className={k} style={{ width: `${(100 * v) / max}%` }} />
            </span>
            <b>{v}</b>
          </div>
        ))
      ) : (
        <p className="empty">No data recorded yet.</p>
      )}
    </div>
  );
}
export function Overview() {
  const { rules, history, catalog, datasets, go, run, reload, busy } = useSpace();
  const tests = history.filter((t) => t.status === "completed");
  const latest = tests[0];
  const valid = rules.filter((r) => r.valid).length;
  const ids = Object.keys(catalog.techniques);
  const coverage = ids.map((id) => rules.filter((r) => r.tags.includes(id)).length);
  const items = [
    ["Saved rules", rules.length],
    ["Validated", valid],
    ["Unvalidated", rules.length - valid],
    [
      "Generated logs",
      datasets.filter((d) => d.source !== "Import").reduce((n, d) => n + d.quantity, 0),
    ],
    ["Total tests", history.length],
    ["Matched events", tests.reduce((n, t) => n + t.matched, 0)],
    ["Latest accuracy", pct(latest?.metrics?.accuracy)],
    ["Latest FP rate", pct(latest?.metrics?.fpr)],
  ];
  return (
    <div className="stack">
      <div className="hero">
        <Terrain />
        <div className="intro">
          <h3>Detection engineering platform</h3>
          <h1>
            Sigma<span>Forge</span>
          </h1>
          <p>Build Sigma rules, test synthetic events and review detection quality on this device.</p>
          <button type="button" className="primary" onClick={() => go("Rule Builder")}>
            Build a rule <ArrowRight size={15} />
          </button>
        </div>
      </div>
      <header>
        <h2>Workspace overview</h2>
        <button type="button" disabled={busy} onClick={() => run(reload, "Workspace refreshed")}>
          <RefreshCw size={15} />
          Refresh data
        </button>
      </header>
      <div className="kpis">
        {items.map(([label, value]) => (
          <div className="panel" key={label}>
            <small>{label}</small>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <small>
        {tests.length} completed, {history.length - tests.length} rejected. Totals use retained
        data. Each rerun counts separately. Latest scope: {latest?.scope || "no tests yet"}.
      </small>
      <div className="split">
        <div className="stack">
          <Chart
            title="Rule validation"
            rows={[
              ["Validated", valid],
              ["Unvalidated", rules.length - valid],
            ]}
          />
          <Chart
            title="Matched events by severity"
            rows={levels.map((level) => [
              level,
              tests.filter((t) => t.rule.level === level).reduce((n, t) => n + t.matched, 0),
            ])}
          />
          <Chart
            title={`ATT&CK · ${coverage.filter(Boolean).length} / ${ids.length} techniques mapped`}
            rows={ids.map((id, i) => [id, coverage[i]])}
          />
        </div>
        <div className="stack">
          <Chart
            title="Detection results · event counts"
            rows={[
              ["Matched", tests.reduce((n, t) => n + t.matched, 0)],
              ["Unmatched", tests.reduce((n, t) => n + t.evaluated - t.matched, 0)],
            ]}
          />
          <div className="panel stack">
            <h2>Latest test · {latest?.scope || "no runs"}</h2>
            {latest ? (
              <>
                <p>{latest.rule.title}</p>
                <Matrix metrics={latest.metrics} />
              </>
            ) : (
              <p className="empty">Run a labeled dataset to see a confusion matrix.</p>
            )}
          </div>
          <Chart
            title="Recent activity · events tested"
            rows={tests
              .slice(0, 5)
              .map((r) => [
                `${new Date(r.created).toLocaleTimeString()} · ${r.id.slice(0, 4)}`,
                r.evaluated,
              ])}
          />
        </div>
      </div>
      <div className="panel stack">
        <h2>Recent detection activity</h2>
        {history.slice(0, 5).map((r) => (
          <p key={r.id}>
            {r.rule.title} · {r.status} · {r.matched}/{r.evaluated} matched ·{" "}
            {new Date(r.created).toLocaleString()}
          </p>
        ))}
        {!history.length && <p>Saved test results will appear here.</p>}
        <div className="actions">
          <button type="button" onClick={() => go("Detection Lab")}>
            Open Detection Lab
          </button>
          <button type="button" onClick={() => go("Test History")}>
            Test History
          </button>
        </div>
      </div>
      <Health />
    </div>
  );
}
export function Attack() {
  const { catalog, rules, history } = useSpace();
  return (
    <div className="stack">
      <p>
        Selected Enterprise techniques from MITRE ATT&CK® · local snapshot, 13 December 2026. Counts
        indicate mapped rules and completed tests of tagged snapshots. A match alone does not confirm
        technique detection.
      </p>
      <div className="split">
        {Object.entries(catalog.techniques).map(([id, [name, tactics, version, description]]) => {
          const related = rules.filter((r) => r.tags.includes(id));
          const tests = history.filter((t) => t.status === "completed" && t.rule.tags.includes(id));
          return (
            <div className="panel stack" key={id}>
              <h3>
                {id} · v{version}
              </h3>
              <h2>{name}</h2>
              <small>{tactics}</small>
              <p>{description}</p>
              <b>
                {related.length ? `${related.length} rules mapped` : "Unmapped"} ·{" "}
                {tests.length ? `${tests.length} tests` : "Untested"}
              </b>
              {related.map((r) => (
                <small key={r.id}>{r.title}</small>
              ))}
              {tests.slice(0, 3).map((t) => (
                <p key={t.id}>
                  {t.datasetTitle} · {t.matched}/{t.evaluated} matched · {t.scope} accuracy{" "}
                  {pct(t.metrics?.accuracy)}
                </p>
              ))}
              <a
                className="good"
                target="_blank"
                rel="noreferrer"
                href={`https://attack.mitre.org/techniques/${id.replace(".", "/")}/`}
              >
                MITRE ATT&CK source ↗
              </a>
            </div>
          );
        })}
      </div>
    </div>
  );
}
export function Reports() {
  const { history, run, show, go } = useSpace();
  return (
    <div className="panel stack">
      <p>
        Export a completed test. JSON includes the complete rule and dataset snapshot. CSV lists event
        outcomes.
      </p>
      <Pages
        items={history.filter((r) => r.status === "completed")}
        render={(r) => (
          <div key={r.id} className="entry">
            <h2>{r.rule.title}</h2>
            <small>
              {new Date(r.created).toLocaleString()} · {r.datasetTitle} · {r.scope} · {r.matched} matched
            </small>
            <Exports id={r.id} />
            <button
              type="button"
              onClick={() =>
                run(async () => {
                  show(await api<Result>(`/runs/${r.id}`));
                  go("Detection Lab");
                })
              }
            >
              Inspect results
            </button>
          </div>
        )}
      />
    </div>
  );
}
export function Settings() {
  const { run, reload, show, go } = useSpace();
  const [amount, set] = useState(localStorage.getItem("quantity") || "50");
  const [theme, apply] = useState(localStorage.getItem("theme") || "Ocean");
  return (
    <div className="stack">
      <div className="panel stack">
        <h2>SigmaForge · Local development</h2>
        <p>
          Preferences stay in this browser. Rules, synthetic datasets and test snapshots are stored in
          local SQLite.
        </p>
        <div className="pair">
          <Select
            label="Default synthetic quantity"
            value={amount}
            options={["10", "50", "100", "500", "1000"]}
            change={(v) => {
              set(v);
              localStorage.setItem("quantity", v);
            }}
          />
          <Select
            label="Dark theme accent"
            options={["Ocean", "Mint"]}
            value={theme}
            change={(v) => {
              apply(v);
              localStorage.setItem("theme", v);
              document.documentElement.dataset.theme = v;
            }}
          />
        </div>
        <div className="actions">
          <button type="button" onClick={() => go("Synthetic Logs")}>
            Manage datasets
          </button>
          <button type="button" onClick={() => go("Rule Library")}>
            Manage rules
          </button>
          <button
            type="button"
            className="bad"
            onClick={() => {
              if (confirm("Permanently delete all test history and its snapshots?"))
                void run(async () => {
                  await api("/runs?confirm=true", undefined, "DELETE");
                  show(undefined);
                  await reload();
                }, "History cleared");
            }}
          >
            Clear test history
          </button>
        </div>
      </div>
      <Health />
    </div>
  );
}
