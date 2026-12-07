"use client";

import { useEffect, useState } from "react";
import { getHealth, type HealthResponse } from "@/lib/api";
import { useT } from "@/lib/i18n";

type State =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error" };

function Pill({ tone, label }: { tone: "good" | "warn" | "bad" | "idle"; label: string }) {
  return <span className={`pill pill-${tone}`}>{label}</span>;
}

export default function HealthCard() {
  const t = useT();
  const [state, setState] = useState<State>({ kind: "loading" });

  // Bumping this number re-runs the health check (used by the "Check again" button).
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((data) => setState({ kind: "ok", data }))
      .catch(() => {
        if (!controller.signal.aborted) setState({ kind: "error" });
      });
    return () => controller.abort();
  }, [attempt]);

  const backend =
    state.kind === "loading" ? <Pill tone="idle" label={t.checking} />
    : state.kind === "error" ? <Pill tone="bad" label={t.statusUnreachable} />
    : <Pill tone="good" label={`${t.statusOk} · v${state.data.version}`} />;

  let database = <Pill tone="idle" label={t.checking} />;
  if (state.kind === "error") database = <Pill tone="idle" label="—" />;
  if (state.kind === "ok") {
    const db = state.data.database;
    const label =
      db.status === "ok" ? `${t.statusOk} · ${db.detail ?? ""}`
      : db.status === "not_configured" ? t.statusNotConfigured
      : t.statusUnreachable;
    database = <Pill tone={db.status === "ok" ? "good" : "warn"} label={label} />;
  }

  return (
    <section className="card" aria-labelledby="status-heading">
      <h2 id="status-heading">{t.systemStatus}</h2>
      <dl className="status">
        <dt>{t.backend}</dt>
        <dd data-testid="backend-status">{backend}</dd>
        <dt>{t.database}</dt>
        <dd data-testid="database-status">{database}</dd>
      </dl>
      <button
        type="button"
        onClick={() => {
          setState({ kind: "loading" });
          setAttempt((n) => n + 1);
        }} disabled={state.kind === "loading"}
      >
        {t.retry}
      </button>
    </section>
  );
}
