"use client";

// The "Today" home screen: a work list built from GET /overview. Each case shows
// the single next step (worked out by the backend, services/overview.py), so a
// person never has to guess where to continue.
//
// Layout (Stage 8.5 step 6, home polish 2026-12-12): three counters that link to
// their screen, each with a line saying why it matters, then two
// columns. Left: the work list, split into "To do" and "Ready for the file".
// Under it, how the work flows. Right: supplier documents and documents to
// check (grouped by case). Nothing here decides anything; it only counts and links.

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { STATUS_PILL } from "@/components/ChecklistView";
import { Badge, Card, EmptyState, PageHeader, SEVERITY_TONE } from "@/components/ui";
import Welcome, { setWelcomeHidden, useWelcomeHidden } from "@/components/Welcome";
import WorkFlow from "@/components/WorkFlow";
import { getOverview, type CaseTodo, type ChecklistStatus, type DocumentTodo, type NextStep, type Overview } from "@/lib/api";
import { useLocale, useT } from "@/lib/i18n";
import { formatMoment, periodLabel } from "@/lib/period";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

// What the Today card shows from the checklist: the states that need action first.
const CHECKLIST_SHOWN: ChecklistStatus[] = ["expired", "missing", "due_soon", "ok"];

// Which case tab the row's button opens (the case page reads the tab from the address hash).
const STEP_TAB: Record<NextStep, string> = {
  add_documents: "",
  review_fields: "#names",
  analyse: "",
  review_flags: "#flags",
  waiting_for_info: "#flags",
  report: "#summary",
};

/** Documents to check, grouped under their case in work-list order; files with no case last. */
function groupDocuments(docs: DocumentTodo[], cases: CaseTodo[]) {
  const groups = cases
    .map((c) => ({ id: c.id, title: c.title as string | null, docs: docs.filter((d) => d.case_id === c.id) }))
    .filter((g) => g.docs.length > 0);
  const known = new Set(cases.map((c) => c.id));
  const loose = docs.filter((d) => !d.case_id || !known.has(d.case_id));
  if (loose.length) groups.push({ id: "none", title: null, docs: loose });
  return groups;
}

/** The case period next to its title on Today (D-054); nothing when there is none. */
function PeriodTag({ c }: { c: CaseTodo }) {
  const t = useT();
  const label = periodLabel(c.period_start, c.period_end, t, useLocale());
  return label ? <span className="muted todo-period"> · {label}</span> : null;
}

/** "Waiting for Altamira: R005 — asked on 9 Dec 2026." */
function WaitingLine({ c }: { c: CaseTodo }) {
  const t = useT();
  const locale = useLocale();
  const asked = c.waiting_asked_at ? formatMoment(c.waiting_asked_at, locale) : null;
  return (
    <div className="todo-step">
      {t.waitingLine(c.supplier_name, c.waiting_rules, asked)}
      {!asked && c.supplier_id && (
        <>
          {" "}
          <Link href={`/checklist?supplier=${c.supplier_id}`}>{t.waitingAskLink}</Link>
        </>
      )}
    </div>
  );
}

export default function TodayView() {
  const t = useT();
  const { workspace, error: wsError } = useWorkspace();
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const locale = useLocale();

  // Reload when the language changes: the demo snapshot's flag title is backend text.
  useEffect(() => {
    if (!workspace) return;
    let stale = false; // a newer load (other language) started: ignore this answer
    getOverview(workspace.id)
      .then((d) => !stale && setData(d))
      .catch((err) => !stale && setError(errorText(err)));
    return () => {
      stale = true;
    };
  }, [workspace, locale]);

  const welcomeHidden = useWelcomeHidden();

  // The page head is the same in every state: the welcome block (for a
  // newcomer), then the "Today" title. Only the content below changes.
  const head = (
    <>
      <Welcome
        demoCaseId={data ? (data.demo_case_id ?? null) : undefined}
        snapshot={data?.demo_snapshot ?? null}
      />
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
  // Three groups: work for the analyst, cases waiting for someone else, cases ready for the file.
  const needWork = data.cases_todo.filter((c) => c.next_step !== "report" && c.next_step !== "waiting_for_info");
  const waiting = data.cases_todo.filter((c) => c.next_step === "waiting_for_info");
  const ready = data.cases_todo.filter((c) => c.next_step === "report");
  // Three counters, most serious first; each says why its number matters (the "so what").
  const high = data.flags_by_severity.high ?? 0;
  const stats = [
    {
      href: "/cases",
      label: t.todayStatHigh,
      value: high,
      tone: high ? "bad" : data.open_flags ? "warn" : "good",
      sub: t.todayStatHighSub(high, data.open_flags),
    },
    {
      href: "/cases",
      label: t.todayStatCases,
      value: needWork.length,
      tone: needWork.length ? "warn" : "good",
      sub: t.todayStatCasesSub(needWork.length),
    },
    {
      href: "/documents",
      label: t.todayStatFields,
      value: data.fields_to_review,
      tone: data.fields_to_review ? "warn" : "good",
      sub: t.todayStatFieldsSub(data.fields_to_review),
    },
  ];
  const docGroups = groupDocuments(data.documents_todo, data.cases_todo);

  const flagBadge = (c: CaseTodo) =>
    c.open_flags > 0 && <Badge tone={SEVERITY_TONE[c.top_severity ?? "info"]}>{t.todayFlagsShort(c.open_flags)}</Badge>;

  return page(
    <>
      <section className="stats stats-3" aria-label={t.todayTitle}>
        {stats.map((s) => (
          <Link key={s.label} href={s.href} className={`stat stat-link stat-${s.tone}`}>
            <span className="stat-value">{s.value}</span>
            <span className="stat-label">{s.label}</span>
            {s.sub && <span className="stat-sub">{s.sub}</span>}
          </Link>
        ))}
      </section>

      <div className="today-layout">
        <div className="stack">
          <Card title={t.todayWorkList} className="today-main">
            {data.cases_todo.length === 0 ? (
              <EmptyState title={t.todayWorkListEmpty} action={<Link href="/cases">{t.casesTitle} →</Link>} />
            ) : (
              <>
                <h3 className="today-sub">{t.todayToDo(needWork.length)}</h3>
                {needWork.length === 0 ? (
                  <p className="note compact">{t.todayAllDone}</p>
                ) : (
                  <ul className="todo-list">
                    {/* The list is sorted most serious first, so only the first row gets the
                        one filled button and the "Start here" mark; the others are outlined. */}
                    {needWork.map((c, i) => (
                      <li key={c.id} className={`todo todo-${c.next_step}${i === 0 ? " todo-first" : ""}`}>
                        <div className="todo-main">
                          {i === 0 && <span className="start-here">{t.todayStartHere}</span>}
                          <Link href={`/cases/${c.id}`} className="todo-title">{c.title}</Link>
                          <PeriodTag c={c} />
                          {/* The button names the step; the line says how much is left. */}
                          <div className="todo-step">{t.todayStepDetail(c.next_step, c)}</div>
                        </div>
                        <div className="todo-side">
                          {flagBadge(c)}
                          <Link
                            href={`/cases/${c.id}${STEP_TAB[c.next_step]}`}
                            className={`button-link small-btn${i === 0 ? "" : " secondary"}`}
                          >
                            {t.nextStepActions[c.next_step]}
                          </Link>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}

                {waiting.length > 0 && (
                  <>
                    <h3 className="today-sub">{t.todayWaiting(waiting.length)}</h3>
                    <p className="muted compact">{t.todayWaitingHint}</p>
                    <ul className="todo-list todo-list-quiet">
                      {waiting.map((c) => (
                        <li key={c.id} className="todo todo-waiting_for_info">
                          <div className="todo-main">
                            <Link href={`/cases/${c.id}`} className="todo-title">{c.title}</Link>
                            <PeriodTag c={c} />
                            <WaitingLine c={c} />
                          </div>
                          <div className="todo-side">
                            {flagBadge(c)}
                            <Link href={`/cases/${c.id}${STEP_TAB.waiting_for_info}`} className="button-link secondary small-btn">
                              {t.nextStepActions.waiting_for_info}
                            </Link>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </>
                )}

                {ready.length > 0 && (
                  <>
                    <h3 className="today-sub">{t.todayReady(ready.length)}</h3>
                    <p className="muted compact">{t.todayReadyHint}</p>
                    <ul className="todo-list todo-list-quiet">
                      {ready.map((c) => (
                        <li key={c.id} className="todo todo-report">
                          <div className="todo-main">
                            <Link href={`/cases/${c.id}`} className="todo-title">{c.title}</Link>
                            <PeriodTag c={c} />
                            <div className="todo-step">{t.todayStepDetail(c.next_step, c)}</div>
                          </div>
                          <div className="todo-side">
                            {flagBadge(c)}
                            <Link href={`/cases/${c.id}${STEP_TAB.report}`} className="button-link secondary small-btn">
                              {t.nextStepActions.report}
                            </Link>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </>
            )}
          </Card>
          <WorkFlow />
        </div>

        <aside className="stack today-side">
          <Card title={t.todayChecklistTitle}>
            {checklistTotal === 0 ? (
              <Link href="/checklist">{t.todayChecklistEmpty}</Link>
            ) : (
              <>
                <ul className="today-counts">
                  {CHECKLIST_SHOWN.map((s) => (
                    <li key={s}>
                      <span className={`pill ${data.checklist[s] ? STATUS_PILL[s] : "pill-idle"}`}>{data.checklist[s]}</span>
                      <span>{t.checklistStatus[s]}</span>
                    </li>
                  ))}
                </ul>
                <Link href="/checklist">{t.todayChecklistLink}</Link>
              </>
            )}
          </Card>

          <Card title={t.todayDocsTitle}>
            {docGroups.length === 0 ? (
              <p className="muted compact">{t.todayDocsEmpty}</p>
            ) : (
              <>
                <p className="muted compact">{t.todayDocsByCase}</p>
                {docGroups.map((g) => (
                  <div key={g.id} className="doc-group">
                    <h3 className="today-sub">
                      {g.title ? <Link href={`/cases/${g.id}`}>{g.title}</Link> : t.todayNoCase}
                    </h3>
                    <ul className="plain-list">
                      {g.docs.map((d) => (
                        <li key={d.id} className="doc-todo">
                          <Link href={`/documents/${d.id}`} title={d.file_name}>{d.file_name}</Link>
                          <span className="pill pill-medium" title={t.todayDocFields(d.pending_fields)}>{t.todayDocFieldsShort(d.pending_fields)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </>
            )}
          </Card>

        </aside>
      </div>
    </>
  );
}
