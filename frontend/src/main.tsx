import { useState, useEffect, useCallback } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  FileCode2,
  ShieldCheck,
  FileBarChart,
  Settings as Gear,
  Grid3X3,
  ScrollText,
  FlaskConical,
  History as Clock,
  Library as Books,
  PanelLeft,
  Monitor,
  ChevronRight,
  ExternalLink,
  Sigma,
  X,
} from "lucide-react";
import { api, demo, Context, type Catalog, type Rule, type Draft } from "./common";
import { Logs, Lab, History } from "./Lab";
import type { Data, Result } from "./common";
import { Editor, Library } from "./Rules";
import { Overview, Reports, Settings, Attack } from "./Dashboard";
import "./style.css";
import "./workspace.css";

const modules = [
  ["Overview", LayoutDashboard],
  ["Rule Builder", FileCode2],
  ["Rule Validator", ShieldCheck],
  ["Rule Library", Books],
  ["Synthetic Logs", ScrollText],
  ["Detection Lab", FlaskConical],
  ["MITRE ATT&CK", Grid3X3],
  ["Reports", FileBarChart],
  ["Test History", Clock],
  ["Settings", Gear],
] as const;

function App() {
  const [page, setPage] = useState("Overview");
  const [toggle, setToggle] = useState(false);
  const [rules, setRules] = useState<Rule[]>([]);
  const [catalog, setCatalog] = useState<Catalog>({ templates: {}, sources: [], techniques: {} });
  const [draft, edit] = useState<Draft>({ yaml: "" });
  const [pending, loading] = useState(0);
  const busy = pending > 0;
  const [message, notify] = useState("");
  const [datasets, setData] = useState<Data[]>([]);
  const [history, setHistory] = useState<Result[]>([]);
  const [scenarios, setScenarios] = useState<Record<string, string[]>>({});
  const [selected, choose] = useState("");
  const [report, show] = useState<Result>();
  const reload = useCallback(async () => {
    const [d, h, s, r, c] = await Promise.all([
      api<Data[]>("/datasets"),
      api<Result[]>("/runs"),
      api<Record<string, string[]>>("/scenarios"),
      api<Rule[]>("/rules"),
      api<Catalog>("/templates"),
    ]);
    setData(d);
    setHistory(h);
    setScenarios(s);
    setRules(r);
    setCatalog(c);
  }, []);
  const run = useCallback(async (task: () => Promise<void>, success = "") => {
    loading((n) => n + 1);
    notify("");
    try {
      await task();
      notify(success);
    } catch (e) {
      notify(`Error · ${e instanceof Error ? e.message : "Check the API"}`);
    } finally {
      loading((n) => n - 1);
    }
  }, []);
  useEffect(() => {
    void run(reload);
  }, [run, reload]);
  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setToggle(false);
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, []);
  function go(name: string) {
    setPage(name);
    if (!catalog.sources.length) void run(reload);
    setToggle(false);
    notify("");
    window.scrollTo(0, 0);
    document.title = `${name} · SigmaForge`;
  }
  const close = () => setToggle(false);
  return (
    <Context.Provider
      value={{
        datasets,
        history,
        scenarios,
        selected,
        choose: (value) => {
          choose(value);
          show(undefined);
        },
        report,
        show,
        rules,
        catalog,
        run,
        reload,
        draft,
        edit: (value) => {
          edit(value);
          show(undefined);
        },
        go,
        busy,
      }}
    >
      <div className={toggle ? "layout toggled" : "layout"}>
        {toggle && <button type="button" className="shade" aria-label="Dismiss menu" onClick={close} />}
        <aside id="sidebar">
          <div className="brand">
            <Sigma size={31} strokeWidth={3} />
            SigmaForge
            <button type="button" className="close" aria-label="Close menu" onClick={close}>
              <X />
            </button>
          </div>
          <nav aria-label="Workspace">
            <h3>Workspace</h3>
            {modules.map(([name, Icon]) => (
              <a
                key={name}
                href={`#${name.replaceAll(" ", "-")}`}
                aria-current={name === page ? "page" : undefined}
                onClick={(e) => {
                  e.preventDefault();
                  go(name);
                }}
              >
                <Icon />
                {name}
              </a>
            ))}
          </nav>
          <a className="docs" href={demo ? "https://github.com/NirmalSRZ6/SigmaForge" : "http://127.0.0.1:8000/docs"} target="_blank" rel="noreferrer">
            <FileCode2 size={18} />
            {demo ? "Source on GitHub" : "API documentation"}
            <ExternalLink size={14} />
          </a>
        </aside>
        <main id="overview">
          <div className="bar">
            <button
              type="button"
              aria-label="Toggle navigation"
              aria-controls="sidebar"
              onClick={() => setToggle(!toggle)}
            >
              <PanelLeft size={19} />
            </button>
            <span>Workspace</span>
            <ChevronRight size={15} />
            {page}
            <small>
              <Monitor size={15} />
              {demo ? "Live demo" : "Local environment"}
            </small>
          </div>
          <div className="content" aria-busy={busy}>
            {demo && (
              <div className="demo-note">
                <strong>Live demo</strong> Use synthetic data only. This server workspace resets
                after 30 minutes of inactivity or a restart. Download results to keep them.
              </div>
            )}
            {busy && <div role="progressbar" aria-label="Working" className="loading" />}
            {message && (
              <button
                type="button"
                title="Dismiss notification"
                className={message.startsWith("Error") ? "toast bad" : "toast good"}
                onClick={() => notify("")}
                aria-live="polite"
              >
                {message}
                <X size={16} />
              </button>
            )}
            {page === "Overview" ? (
              <Overview />
            ) : (
              <>
                <header>
                  <h2>{page}</h2>
                </header>
                {page === "Settings" && <Settings />}
                {page === "MITRE ATT&CK" && <Attack />}
                {page === "Reports" && <Reports />}
                {page === "Rule Builder" && <Editor builder />}
                {page === "Rule Validator" && <Editor />}
                {page === "Synthetic Logs" && <Logs />}
                {page === "Detection Lab" && <Lab />}
                {page === "Test History" && <History />}
                {page === "Rule Library" && <Library />}
              </>
            )}
          </div>
        </main>
      </div>
    </Context.Provider>
  );
}
document.documentElement.dataset.theme = localStorage.getItem("theme") || "Ocean";
const root = document.getElementById("root");
if (root) createRoot(root).render(<App />);
