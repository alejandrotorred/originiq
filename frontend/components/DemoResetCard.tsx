"use client";

// "Reset demo data" (Flow D): wipes the demo workspace and reloads the three
// ready-made cases with their known flags. Only shown for a demo workspace; the
// backend refuses the reset for any other workspace too.

import { useState } from "react";
import { resetDemo } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

export default function DemoResetCard() {
  const t = useT();
  const { workspace } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!workspace || !workspace.is_demo) return null;
  const ws = workspace.id;

  async function onReset() {
    if (!window.confirm(t.resetConfirm)) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const r = await resetDemo(ws);
      setMessage(t.resetDone(r.cases, r.documents, r.open_flags));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card" aria-labelledby="reset-heading">
      <h2 id="reset-heading">{t.resetTitle}</h2>
      <p className="note compact">{t.resetIntro}</p>
      <div className="actions top">
        <button type="button" className="secondary" onClick={onReset} disabled={busy}>
          {busy ? t.resetBusy : t.resetButton}
        </button>
        <span className="note compact" role="status">
          {message}
        </span>
      </div>
      {error && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {error}
        </p>
      )}
    </section>
  );
}
