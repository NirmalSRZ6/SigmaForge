import { useState } from "react";
import {
  api,
  base,
  Badge,
  download,
  levels,
  Pages,
  Select,
  useSpace,
  type Check,
  type Rule,
} from "./common";

function Preview({ text }: { text: string }) {
  const counts = new Map<string, number>();
  return (
    <pre>
      {text.split("\n").map((line) => {
        const occurrence = (counts.get(line) ?? 0) + 1;
        counts.set(line, occurrence);
        const n = line.indexOf(":");
        return (
          <div key={`${occurrence}:${line}`}>
            {n > 0 ? (
              <>
                <span className="good">{line.slice(0, n + 1)}</span>
                {line.slice(n + 1)}
              </>
            ) : (
              line || " "
            )}
          </div>
        );
      })}
    </pre>
  );
}
export function Feedback({ check }: { check: Check }) {
  return (
    <div role="status" className="note">
      <b className={check.valid ? "good" : "bad"}>
        {check.valid ? "Validated with pySigma" : "Validation failed"}
      </b>
      <p>
        pySigma structure · {check.structure} / Local engine ·{" "}
        {check.local ? "supported" : "unavailable"}
      </p>
      {check.metadata && (
        <p>
          {check.metadata.title} · {check.metadata.category} · {check.metadata.level} ·{" "}
          {check.metadata.tags.join(", ")}
        </p>
      )}
      {check.errors.map((m) => (
        <p key={m} className="bad">
          {m}
        </p>
      ))}
      {check.warnings.map((m) => (
        <p key={m}>Warning: {m}</p>
      ))}
      <p>{check.advice}</p>
      <details>
        <summary>Supported features and limits</summary>
        {check.supported} {check.unsupported}
      </details>
    </div>
  );
}
export function Editor({ builder = false }: { builder?: boolean }) {
  const { catalog, draft, edit, run, reload, go, busy } = useSpace();
  const [idea, setIdea] = useState("");
  const [key, setKey] = useState("failure");
  const [fields, set] = useState<Record<string, string>>({});
  const [tags, setTags] = useState<string[]>([]);
  const [check, result] = useState<Check>();
  const update = (k: string) => (v: string) => set({ ...fields, [k]: v });
  const write = (yaml: string) => {
    edit({ ...draft, yaml });
    result(undefined);
  };
  const input = (k: string, label: string, type = "text") => (
    <label>
      {label}
      <input type={type} value={fields[k] || ""} onChange={(e) => update(k)(e.target.value)} />
    </label>
  );
  function generate() {
    result(undefined);
    return run(async () => {
      const metadata: Record<string, string | string[]> = {};
      for (const [k, v] of Object.entries(fields)) {
        if (v.trim() && !["source", "selection"].includes(k))
          metadata[k] = ["references", "falsepositives"].includes(k) ? v.split("\n").filter(Boolean) : v;
      }
      if (tags.length) metadata.tags = tags.map((t) => `attack.${t.toLowerCase()}`);
      const data = await api<Check & { yaml: string; key: string }>("/generate", {
        idea,
        key,
        metadata,
        source: fields.source || "",
        selection: fields.selection || "",
      });
      setKey(data.key);
      edit({ yaml: data.yaml });
      result(data);
    });
  }
  const validate = () => api<Check>("/validate", { yaml: draft.yaml });
  function save() {
    return run(async () => {
      const validation = await validate();
      result(validation);
      if (!validation.valid) throw Error("Correct validation errors before saving.");
      const saved = await api<Rule>(
        `/rules${draft.id ? `/${draft.id}` : ""}`,
        { yaml: draft.yaml },
        draft.id ? "PUT" : "POST",
      );
      edit({ id: saved.id, yaml: saved.yaml });
      await reload();
    }, "Saved to Rule Library");
  }
  return (
    <div className="split">
      {builder && (
        <div className="panel stack">
          <h2>Detection idea</h2>
          <label>
            Describe one behavior
            <textarea
              rows={3}
              placeholder="Detect 5 failed logins within 10 minutes"
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
            />
          </label>
          <small>Ideas take priority over the template. Review the exact criteria before saving.</small>
          <Select
            label="Template"
            value={key}
            options={catalog.templates}
            change={(v) => {
              setIdea("");
              setKey(v);
            }}
          />
          <button type="button" className="primary" disabled={busy} onClick={generate}>
            Generate rule
          </button>
          <h2>Rule details</h2>
          <small>Optional overrides for generation. Blank fields inherit the template.</small>
          {input("title", "Rule title")}
          {input("description", "Description")}
          <div className="pair">
            {input("author", "Author")}
            {input("date", "Creation date", "date")}
          </div>
          {input("id", "Rule ID · UUID")}
          <div className="pair">
            <Select
              label="Status"
              options={["experimental", "test", "stable", "deprecated", "unsupported"]}
              value={fields.status || ""}
              empty="Default"
              change={update("status")}
            />
            <Select
              label="Severity"
              options={levels}
              value={fields.level || ""}
              empty="Default"
              change={update("level")}
            />
          </div>
          <Select
            label="Log source"
            options={catalog.sources}
            value={fields.source || ""}
            empty="Template source"
            change={update("source")}
          />
          <label>
            Detection conditions · single rule YAML
            <textarea
              rows={4}
              placeholder={"selection:\n  EventID: 4625\ncondition: selection"}
              value={fields.selection || ""}
              onChange={(e) => update("selection")(e.target.value)}
            />
          </label>
          {["references", "falsepositives"].map((k, i) => (
            <label key={k}>
              {i ? "False positives" : "References"} · one per line
              <textarea rows={2} value={fields[k] || ""} onChange={(e) => update(k)(e.target.value)} />
            </label>
          ))}
          <label>
            MITRE ATT&CK · multiple
            <select
              multiple
              value={tags}
              onChange={(e) => setTags([...e.target.selectedOptions].map((o) => o.value))}
            >
              {Object.entries(catalog.techniques).map(([k, v]) => (
                <option key={k} value={k}>
                  {k} · {v[0]}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="primary" onClick={generate} disabled={busy}>
            Generate with details
          </button>
        </div>
      )}
      <div className="panel stack">
        <h2>{draft.id ? "Edit saved rule" : "Sigma YAML"}</h2>
        <div className="actions">
          <label className="file">
            Import YAML
            <input
              type="file"
              accept=".yaml,.yml"
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f)
                  void run(async () => {
                    if (f.size > 32768) throw Error("Maximum 32 KiB");
                    edit({ yaml: await f.text() });
                    result(undefined);
                  });
              }}
            />
          </label>
          <button
            type="button"
            onClick={() => {
              edit({ yaml: "" });
              result(undefined);
            }}
          >
            New
          </button>
          <button
            type="button"
            disabled={!draft.yaml}
            onClick={() => run(() => navigator.clipboard.writeText(draft.yaml), "Copied")}
          >
            Copy
          </button>
          <button type="button" disabled={!draft.yaml} onClick={() => download(draft.yaml, "sigma.yml")}>
            Download YAML
          </button>
        </div>
        <textarea
          maxLength={32768}
          aria-label="Sigma YAML"
          className="code"
          rows={19}
          spellCheck={false}
          value={draft.yaml}
          onChange={(e) => write(e.target.value)}
          placeholder="Paste Sigma YAML or generate a rule"
        />
        <div className="actions">
          <button
            type="button"
            onClick={() => run(async () => result(await validate()))}
            disabled={busy}
          >
            Validate
          </button>
          <button type="button" className="primary" disabled={!draft.yaml || busy} onClick={save}>
            {draft.id ? "Update rule" : "Save rule"}
          </button>
          <button type="button" onClick={() => go("Rule Library")}>
            Library
          </button>
        </div>
        {check && <Feedback check={check} />}
        {builder && (
          <details open>
            <summary>Live YAML preview</summary>
            <Preview text={draft.yaml} />
          </details>
        )}
      </div>
      {!builder && (
        <div className="panel stack">
          <h2>Live preview</h2>
          <Preview text={draft.yaml} />
        </div>
      )}
    </div>
  );
}
export function Library() {
  const { rules, history, catalog, go, edit, run, reload, draft } = useSpace();
  const tested = new Set(
    history.filter((t) => t.status === "completed" && t.rule.revision).map((t) => t.rule.revision),
  );
  const [filters, set] = useState<Record<string, string>>({});
  const pick = (key: string, options: string[]) => (
    <Select
      label={key}
      options={options}
      value={filters[key] || ""}
      empty="All"
      change={(v) => set({ ...filters, [key]: v })}
    />
  );
  const rows = rules.filter(
    (r) =>
      (!filters.Search ||
        [r.title, r.id, r.yaml].join(" ").toLowerCase().includes(filters.Search.toLowerCase())) &&
      (!filters.Category || r.category === filters.Category) &&
      (!filters.Severity || r.level === filters.Severity) &&
      (!filters.Technique || r.tags.includes(filters.Technique)) &&
      (!filters.Validation || !!r.valid === (filters.Validation === "Validated")),
  );
  return (
    <div className="panel stack">
      <div className="actions">
        <label>
          Search
          <input type="search" onChange={(e) => set({ ...filters, Search: e.target.value })} />
        </label>
        {pick("Category", [...new Set(rules.map((r) => r.category))])}
        {pick("Severity", levels)}
        {pick("Technique", Object.keys(catalog.techniques))}
        {pick("Validation", ["Validated", "Unvalidated"])}
      </div>
      <small>{rows.length} rules · expand a title for details</small>
      <Pages
        items={rows}
        render={(r) => (
          <div key={r.id} className="entry">
            <details>
              <summary>
                {r.title} <Badge value={r.level} />
              </summary>
              <Preview text={r.yaml} />
            </details>
            <small>
              {r.category} · {r.valid ? "Validated" : "Unvalidated"} · {r.bundled ? "Example" : "Local"}{" "}
              {r.tags.join(" ")} ·{" "}
              {r.revision && tested.has(r.revision)
                ? "Current revision tested"
                : "No test verified for this revision"}
            </small>
            <div className="actions">
              <button
                type="button"
                onClick={() => {
                  edit(r);
                  go("Rule Validator");
                }}
              >
                Edit
              </button>
              <button
                type="button"
                onClick={() =>
                  run(async () => {
                    await api(`/rules/${r.id}/duplicate`, {});
                    await reload();
                  }, "Duplicated")
                }
              >
                Duplicate
              </button>
              <a href={`${base}/rules/${r.id}/download`}>Download</a>
              <button
                type="button"
                onClick={() => {
                  edit(r);
                  go("Detection Lab");
                }}
              >
                Test rule
              </button>
              <button
                type="button"
                className="bad"
                onClick={() => {
                  if (confirm(`Delete ${r.title}?`))
                    void run(async () => {
                      await api(`/rules/${r.id}`, undefined, "DELETE");
                      if (draft.id === r.id) edit({ yaml: "" });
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
