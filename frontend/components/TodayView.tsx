"use client";

// The "Today" home screen: a work list built from GET /overview. Each case shows
// the single next step (worked out by the backend, services/overview.py), so a
// person never has to guess where to continue.

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { STATUS_PILL } from "@/components/ChecklistView";
import { Badge, PageHeader, SEVERITY_TONE } from "@/components/ui";
import Welcome, { setWelcomeHidden, useWelcomeHidden } from "@/components/Welcome";
import { getOverview, type ChecklistStatus, type Overview } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

// What the Today card shows from the checklist: the states that need action first.
const CHECKLIST_SHOWN: ChecklistStatus[] = ["expired", "missing", "due_soon", "ok"];

export default function TodayView() {
  const t = useT();
  const { workspace, error: wsError } = useWorkspace();
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!workspace) return;
    getOverview(workspace.id)
      .then(setData)
      .catch((err) => setError(errorText(err)));
  }, [workspace]);

  const welcomeHidden = useWelcomeHidden();

  // The page head is the same in every state: the welcome block (for a
  // newcomer), then the "Today" title. Only the work list below changes.
  const head = (
    <>
      <Welcome demoCaseId={data?.demo_case_id ?? null} />
      <PageHeader
        title={t.todayTitle}
        lead={t.todayIntro}
        actions={
          welcomeHidden && (
            <button type="button" className="secondary small-btn" onClick={() => setWelcomeHidden(false)}>
              {t.welcomeShow}
            </button>
          )
        }
      />
    </>
  );
  const page = (body: ReactNode) => (
    <div className="stack">
      <div>{head}</div>
      {body}
    </div>
  );

  if (wsError || error) return page(<p className="alert">{t.importErrorPrefix} {wsError ?? error}</p>);
  if (workspace === null) return page(<p className="alert">{t.importNoWorkspace}</p>);
  if (!data) return page(<p className="muted">{t.todayLoading}</p>);

  const checklistTotal = Object.values(data.checklist).reduce((a, b) => a + b, 0);
  const needWork = data.cases_todo.filter((c) => c.next_step !== "report");
  const stats = [
    { label: t.todayStatCases, value: needWork.length, tone: needWork.length ? "warn" : "good" },
    { label: t.todayStatFlags, value: data.open_flags, tone: data.open_flags ? "bad" : "good" },
    { label: t.todayStatFields, value: data.fields_to_review, tone: data.fields_to_review ? "warn" : "good" },
    { label: t.todayStatMaster, value: `${data.suppliers} / ${data.products}`, tone: "idle" },
  ];

  return page(
    <>
      <section className="stats" aria-label={t.todayTitle}>
        {stats.map((s) => (
          <div key={s.label} className={`stat stat-${s.tone}`}>
            <div className="stat-value">{s.value}</div>
            <div className="stat-label">{s.label}</div>
          </div>
        ))}
      </section>

      <section className="card">
        <h2>{t.todayChecklistTitle}</h2>
        {checklistTotal === 0 ? (
          <Link href="/checklist">{t.todayChecklistEmpty}</Link>
        ) : (
          <div className="chase-tags">
            {CHECKLIST_SHOWN.map((s) => (
              <span key={s} className={`pill ${data.checklist[s] ? STATUS_PILL[s] : "pill-idle"}`}>
                {data.checklist[s]} · {t.checklistStatus[s]}
              </span>
            ))}
            <Link href="/checklist" className="spaced">{t.todayChecklistLink}</Link>
          </div>
        )}
      </section>

      <section className="card">
        <h2>{t.todayWorkList}</h2>
        {data.cases_todo.length === 0 ? (
          <p className="muted">{t.todayWorkListEmpty}</p>
        ) : (
          <>
            {needWork.length === 0 && <p className="note compact">{t.todayAllDone}</p>}
            <ul className="todo-list">
              {data.cases_todo.map((c) => (
                <li key={c.id} className={`todo todo-${c.next_step}`}>
                  <div className="todo-main">
                    <Link href={`/cases/${c.id}`} className="todo-title">{c.title}</Link>
                    <div className="todo-step">
                      <strong>{t.nextStepLabels[c.next_step]}</strong>
                      <span className="muted"> — {t.nextStepHints[c.next_step]}</span>
                    </div>
                  </div>
                  <div className="todo-side">
                    {c.open_flags > 0 && (
                      <Badge tone={SEVERITY_TONE[c.top_severity ?? "info"]}>{t.todayFlagsShort(c.open_flags)}</Badge>
                    )}
                    <Link href={`/cases/${c.id}`} className="button-link">{t.todayOpen}</Link>
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>

      <section className="card">
        <h2>{t.todayDocsTitle}</h2>
        {data.documents_todo.length === 0 ? (
          <p className="muted">{t.todayDocsEmpty}</p>
        ) : (
          <ul className="plain-list">
            {data.documents_todo.map((d) => (
              <li key={d.id} className="doc-todo">
                <Link href={`/documents/${d.id}`}>{d.file_name}</Link>
                <span className="pill pill-warn">{t.todayDocFields(d.pending_fields)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
