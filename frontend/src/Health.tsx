import { useEffect, useState, useCallback } from "react";
import { Activity, Box, Database, RefreshCw, Server, type LucideIcon } from "lucide-react";

import { base } from "./common";
const api = `${base}/health`;
type Result = { status: "healthy" | "degraded" | "offline"; version?: string };

async function check(): Promise<Result> {
  try {
    const response = await fetch(api, { signal: AbortSignal.timeout(5000), cache: "no-store" });
    const data = await response.json();
    if (data.backend === "connected" && typeof data.version === "string") {
      if (response.status === 200 && data.status === "healthy" && data.database === "connected")
        return { status: "healthy", version: data.version };
      if (response.status === 503 && data.status === "degraded" && data.database === "unavailable")
        return { status: "degraded", version: data.version };
    }
  } catch {
    // A blocked or timed-out request cannot establish database state.
  }
  return { status: "offline" };
}

function Card({
  icon: Icon,
  title,
  value,
  detail,
  tone = "",
}: {
  icon: LucideIcon;
  title: string;
  value: string;
  detail: string;
  tone?: string;
}) {
  return (
    <article className={tone}>
      <div className="label">
        <Icon size={19} />
        {title}
      </div>
      <strong>
        {tone && <i />}
        {value}
      </strong>
      <small>{detail}</small>
    </article>
  );
}

export default function Health() {
  const [result, setResult] = useState<Result>();
  const [busy, setBusy] = useState(false);
  const [time, setTime] = useState("");
  const refresh = useCallback(async () => {
    setBusy(true);
    setResult(await check());
    setTime(new Date().toLocaleTimeString());
    setBusy(false);
  }, []);
  useEffect(() => {
    void refresh();
  }, [refresh]);
  const online = !!result?.version;
  const ok = result?.status === "healthy";
  const pending = result ? "Unknown" : "Checking";
  return (
    <section id="health">
      <header>
        <h2>
          <Activity />
          System health
        </h2>
        <button type="button" disabled={busy} onClick={refresh}>
          <RefreshCw size={15} />
          {busy ? "Checking" : "Refresh"}
        </button>
      </header>
      <div aria-live="polite">
        <div className="cards">
          <Card
            icon={Server}
            title="Backend API"
            detail="FastAPI"
            tone={online ? "good" : result ? "bad" : "wait"}
            value={online ? "Connected" : result ? "Unreachable" : pending}
          />
          <Card
            icon={Database}
            title="Database"
            detail="SQLite"
            tone={ok ? "good" : online ? "bad" : "wait"}
            value={ok ? "Connected" : online ? "Unavailable" : pending}
          />
          <Card
            icon={Box}
            title="Application version"
            detail="SigmaForge"
            value={online ? `v${result?.version}` : pending}
          />
        </div>
        <div className="summary">
          <span className={ok ? "good" : result ? "bad" : "wait"}>
            <i />
            {ok
              ? "All systems operational"
              : online
                ? "Database check failed"
                : result
                  ? "Cannot reach the API"
                  : "Checking services"}
          </span>
          {time && <small>Last checked {time}</small>}
        </div>
      </div>
    </section>
  );
}
