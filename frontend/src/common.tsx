import { createContext, useContext, useState, type ReactNode } from "react";

export const demo = import.meta.env?.VITE_DEMO === "1";
export const base = demo ? "/api/v1" : "http://127.0.0.1:8000/api/v1";
export async function api<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const response = await fetch(base + path, {
    method,
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => null);
    throw Error(problem?.error?.message || "Request failed. Please refresh and try again.");
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export function download(data: string, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([data], {
      type: name.endsWith(".jsonl")
        ? "application/jsonl"
        : name.endsWith(".json")
          ? "application/json"
          : "application/yaml",
    }),
  );
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
export type Rule = {
  revision?: string;
  title: string;
  id: string;
  level: string;
  tags: string[];
  yaml: string;
  category: string;
  valid: boolean;
  modified: string;
  bundled: boolean;
};
export type Catalog = {
  templates: Record<string, string>;
  sources: string[];
  techniques: Record<string, string[]>;
};
export type Check = {
  structure: string;
  local: boolean;
  valid: boolean;
  errors: string[];
  warnings: string[];
  metadata?: Rule;
  supported: string;
  unsupported: string;
  advice: string;
};
export type Draft = { yaml: string; id?: string };
export type EventRow = {
  id: string;
  Timestamp: string;
  source: string;
  label?: boolean;
  [key: string]: unknown;
};
export type Data = {
  id: string;
  title: string;
  quantity: number;
  created: string;
  source: string;
  positives?: number;
  description: string;
  events: EventRow[];
  truth: boolean | null;
};
export type Metrics = Record<string, number | null>;
export type Result = {
  id: string;
  created: string;
  status: string;
  rule: Rule;
  yaml: string;
  datasetTitle: string;
  dataset: Data;
  duration: number;
  evaluated: number;
  matched: number;
  scope: string;
  metrics: Metrics | null;
  ids: string[];
  warnings: string[];
  explanation: string[];
  fields: string[];
  correlations: string[];
};
export type Workspace = {
  datasets: Data[];
  history: Result[];
  scenarios: Record<string, string[]>;
  selected: string;
  choose: (v: string) => void;
  report?: Result;
  show: (v?: Result) => void;
  rules: Rule[];
  catalog: Catalog;
  draft: Draft;
  edit: (d: Draft) => void;
  go: (page: string) => void;
  run: (task: () => Promise<void>, success?: string) => Promise<void>;
  reload: () => Promise<void>;
  busy: boolean;
};
export const Context = createContext<Workspace | null>(null);
export function useSpace() {
  const state = useContext(Context);
  if (!state) throw Error("Missing workspace");
  return state;
}
export const levels = ["informational", "low", "medium", "high", "critical"];
export function Select({
  label,
  value,
  options,
  change,
  empty,
}: {
  label: string;
  value: string;
  options: string[] | Record<string, string>;
  change: (v: string) => void;
  empty?: string;
}) {
  return (
    <label>
      {label}
      <select aria-label={label} value={value} onChange={(e) => change(e.target.value)}>
        {empty && <option value="">{empty}</option>}
        {(Array.isArray(options) ? options.map((k) => [k, k]) : Object.entries(options)).map(
          ([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ),
        )}
      </select>
    </label>
  );
}
export function Pages<T>({ items, render }: { items: T[]; render: (v: T) => ReactNode }) {
  const [offset, set] = useState(0);
  const start = offset >= items.length ? 0 : offset;
  if (!items.length) return <p className="empty">No records to show.</p>;
  return (
    <>
      {items.slice(start, start + 10).map(render)}
      {items.length > 10 && (
        <footer>
          <button type="button" disabled={!start} onClick={() => set(start - 10)}>
            Previous
          </button>
          {start + 1}–{Math.min(items.length, start + 10)} of {items.length}
          <button type="button" disabled={start + 10 >= items.length} onClick={() => set(start + 10)}>
            Next
          </button>
        </footer>
      )}
    </>
  );
}
export function Badge({ value }: { value: string }) {
  return <span className={`badge ${value}`}>{value}</span>;
}
export function Exports({ id }: { id: string }) {
  return (
    <div className="actions">
      {["pdf", "csv", "json"].map((format) => (
        <a key={format} href={`${base}/runs/${id}/export/${format}`}>
          Export {format.toUpperCase()}
        </a>
      ))}
    </div>
  );
}
