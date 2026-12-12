"use client";

// One investigation case (layout: Stage 8.5 step 6, D-053):
//  - header: title, supplier + product, Analyse and the report buttons,
//  - "Next step" box (the same rule as the Today screen, worked out by the backend),
//  - tabs: Flags · Who says what · Summary · Names and fields · Conclusion,
//  - side column: "Case at a glance" (the five dimensions) and the documents.
// The backend does all the work; this screen only shows results and sends decisions.

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { DimensionList, FlagList } from "@/components/CaseDashboard";
import { ArchivedNotice, ManageCard, PeriodLine } from "@/components/CaseManage";
import ConclusionPanel from "@/components/ConclusionPanel";
import NarrativePanel from "@/components/NarrativePanel";
import { Breadcrumbs } from "@/components/ui";
import WhoSaysWhat from "@/components/WhoSaysWhat";
import {
  analyzeCase,
  archiveCase,
  attachDocument,
  deleteCase,
  restoreCase,
  setCasePeriod,
  downloadCaseReport,
  openCaseReport,
  decideFlag,
  decideMatch,
  detachDocument,
  getCase,
  listDocuments,
  type CaseDetail,
  type DocumentSummary,
  type Flag,
  type FlagDecision,
  type Match,
  type Mention,
  type SetAside,
} from "@/lib/api";
import type { Copy } from "@/lib/copy";
import { useLocale, useT } from "@/lib/i18n";
import { formatMoment, periodLabel } from "@/lib/period";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

const MATCH_PILL: Record<Match["status"], string> = {
  pending: "pill-warn",
  confirmed: "pill-good",
  rejected: "pill-bad",
};

function fieldLabel(t: Copy, name: string): string {
  return t.fieldLabels[name] ?? name;
}

function MentionList({ title, intro, items, testId }: { title: string; intro: string; items: Mention[]; testId: string }) {
  const t = useT();
  if (items.length === 0) return null;
  return (
    <section className="card" data-testid={testId}>
      <h2>{title}</h2>
      <p className="note compact">{intro}</p>
      <ul className="plain-list">
        {items.map((m) => (
          <li key={m.extraction_id}>
            {fieldLabel(t, m.field_name)}: “{m.raw_value}” — {m.document_name}{" "}
            <Link href={`/documents/${m.document_id}`}>{t.openInDocument}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

// Origin lines about other part numbers in a multi-product document (D-052).
function SetAsideList({ items }: { items: SetAside[] }) {
  const t = useT();
  if (items.length === 0) return null;
  return (
    <section className="card" data-testid="set-aside">
      <h2>{t.setAsideTitle}</h2>
      <p className="note compact">{t.setAsideIntro}</p>
      <ul className="plain-list">
        {items.map((m) => (
          <li key={m.extraction_id}>
            {fieldLabel(t, m.field_name)}: “{m.raw_value}” {t.setAsideFor(m.part_number)} — {m.document_name}{" "}
            <Link href={`/documents/${m.document_id}`}>{t.openInDocument}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

const TABS = ["flags", "who", "summary", "names", "conclusion"] as const;
type Tab = (typeof TABS)[number];

/** The tab named in the address (#who), or the one holding a flag (#flag-…). */
function tabFromHash(): Tab | null {
  if (typeof window === "undefined") return null;
  const hash = window.location.hash.slice(1);
  if (hash.startsWith("flag-")) return "flags";
  return (TABS as readonly string[]).includes(hash) ? (hash as Tab) : null;
}

/** Open the flag named in the address (#flag-…) and scroll to it, after the Flags tab shows. */
function openFlagFromHash() {
  const id = window.location.hash.slice(1);
  if (!id.startsWith("flag-")) return;
  // Wait one frame so the Flags tab is visible before scrolling to the flag.
  requestAnimationFrame(() => {
    const el = document.getElementById(id);
    if (el instanceof HTMLDetailsElement) el.open = true;
    el?.scrollIntoView({ block: "start" });
  });
}

export default function CaseView({ caseId }: { caseId: string }) {
  const t = useT();
  const { workspace, error: workspaceError } = useWorkspace();
  const router = useRouter();
  const [detail, setDetail] = useState<CaseDetail | null>(null);
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [attachId, setAttachId] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>(() => tabFromHash() ?? "flags");
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  // Reload when the language changes: flag texts come from the backend (D-041).
  const locale = useLocale();
  useEffect(() => {
    if (!workspace) return;
    let stale = false; // a newer load (other language) started: ignore this answer
    Promise.all([getCase(workspace.id, caseId), listDocuments(workspace.id)])
      .then(([c, docs]) => {
        if (stale) return;
        setDetail(c);
        setDocuments(docs);
      })
      .catch((err) => !stale && setError(errorText(err)));
    return () => {
      stale = true;
    };
  }, [workspace, caseId, locale]);

  // A link such as "Go to flag" (#flag-…) opens the Flags tab and that flag.
  useEffect(() => {
    const onHash = () => {
      const next = tabFromHash();
      if (next) setTab(next);
      openFlagFromHash();
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Arriving from another page with #flag-… (e.g. the home page example): the flags
  // exist only once the case has loaded, so open that flag then. Once per visit, not
  // again when a language change reloads the case.
  const flagOpened = useRef(false);
  useEffect(() => {
    if (!detail || flagOpened.current) return;
    flagOpened.current = true;
    openFlagFromHash();
  }, [detail]);

  function chooseTab(next: Tab) {
    setTab(next);
    history.replaceState(null, "", `#${next}`);
  }

  // Left/right arrows move between tabs (the usual keyboard pattern for tabs).
  function onTabKey(e: KeyboardEvent<HTMLButtonElement>) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const i = TABS.indexOf(tab);
    const next = TABS[(i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length];
    chooseTab(next);
    tabRefs.current[next]?.focus();
  }

  /** Run one action; show its error, keep the screen in sync with the server. True when it worked. */
  async function run(key: string, action: () => Promise<void>): Promise<boolean> {
    setBusy(key);
    setError(null);
    setMessage(null);
    try {
      await action();
      return true;
    } catch (err) {
      setError(errorText(err));
      return false;
    } finally {
      setBusy(null);
    }
  }

  // The browser tab names the case, so several open cases can be told apart.
  const caseTitle = detail?.title;
  useEffect(() => {
    if (caseTitle) document.title = `${caseTitle} · ${t.appName}`;
  }, [caseTitle, t.appName]);

  const crumbs = (current?: string) => (
    <Breadcrumbs label={t.breadcrumbLabel} items={[{ href: "/cases", label: t.navCases }]} current={current} />
  );

  if (workspace === undefined || (workspace && !detail && !error)) {
    return (
      <>
        {crumbs()}
        <p>{t.checking}</p>
      </>
    );
  }
  const shownError = error ?? workspaceError;
  if (!workspace || !detail) {
    return (
      <>
        {crumbs()}
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      </>
    );
  }
  const ws = workspace.id;

  const refreshDocs = async () => setDocuments(await listDocuments(ws));
  const free = documents.filter((d) => d.case_id === null);

  const onAnalyze = () =>
    run("analyze", async () => {
      const result = await analyzeCase(ws, caseId);
      setDetail(result.case);
      setMessage(t.caseAnalyzeDone(result.claims, result.open_flags, result.new_flags, result.resolved_flags));
    });
  const onAttach = () =>
    run("attach", async () => {
      setDetail(await attachDocument(ws, caseId, attachId));
      setAttachId("");
      await refreshDocs();
    });
  const onDetach = (documentId: string) =>
    run(`detach-${documentId}`, async () => {
      setDetail(await detachDocument(ws, caseId, documentId));
      await refreshDocs();
    });
  const onFlagDecision = (flag: Flag, decision: FlagDecision, note: string) =>
    run(`flag-${flag.id}`, async () => {
      const updated = await decideFlag(ws, flag.id, decision, note.trim() || undefined);
      setDetail({ ...detail, flags: detail.flags.map((f) => (f.id === updated.id ? updated : f)) });
    });
  const onPeriod = async (start: string | null, end: string | null) => {
    const updated = await setCasePeriod(ws, caseId, start, end);
    setDetail(updated);
    const label = periodLabel(updated.period_start, updated.period_end, t, locale);
    setMessage(label ? t.periodSaved(label) : t.periodCleared);
  };
  const onArchive = () =>
    run("archive", async () => {
      setDetail(await archiveCase(ws, caseId));
      setMessage(t.caseArchivedDone);
    });
  const onRestore = () =>
    run("restore", async () => {
      setDetail(await restoreCase(ws, caseId));
      setMessage(t.caseRestored);
    });
  const onDelete = (typedTitle: string) =>
    run("delete", async () => {
      await deleteCase(ws, caseId, typedTitle);
      router.push("/cases");
    });
  const onDecide = (m: Match, decision: "confirm" | "reject") =>
    run(`match-${m.id}`, async () => {
      await decideMatch(ws, m.id, decision);
      // Confirming one candidate rejects the others for the same mention: reload all.
      setDetail(await getCase(ws, caseId));
    });

  const supplier = detail.supplier
    ? `${detail.supplier.supplier_code} · ${detail.supplier.legal_name}`
    : t.caseNoSubject;
  const product = detail.product ? `${detail.product.sku} · ${detail.product.name}` : t.caseNoSubject;

  const analysed = detail.analyzed_at !== null;
  const openFlags = detail.flags.filter((f) => f.status === "open").length;
  const pendingMatches = detail.matches.filter((m) => m.status === "pending").length;
  const namesToCheck = pendingMatches + detail.needs_review.length;
  const tabLabels: Record<Tab, string> = {
    flags: t.caseTabFlags(openFlags),
    who: t.caseTabWho,
    summary: t.caseTabSummary,
    names: t.caseTabNames(namesToCheck),
    conclusion: t.caseTabConclusion,
  };
  const openReport = () => openCaseReport(ws, caseId).catch((err) => setError(errorText(err)));
  const downloadReport = () => downloadCaseReport(ws, caseId).catch((err) => setError(errorText(err)));
  const reportButtons = (
    <>
      <button type="button" className="secondary" data-testid="report-link" onClick={openReport}>
        {t.reportOpen}
      </button>
      <button type="button" className="secondary" onClick={downloadReport}>
        {t.reportDownload}
      </button>
    </>
  );

  // What the "Next step" button does for each step.
  const nextAction: Record<string, () => void> = {
    add_documents: () => document.getElementById("attach-select")?.focus(),
    review_fields: () => chooseTab("names"),
    analyse: onAnalyze,
    review_flags: () => chooseTab("flags"),
    waiting_for_info: () => chooseTab("flags"),
    report: openReport,
  };
  const panel = (id: Tab) => ({
    id: `panel-${id}`,
    role: "tabpanel",
    "aria-labelledby": `tab-${id}`,
    hidden: tab !== id,
    className: "stack",
  });

  return (
    <div className="stack">
      <header className="case-header">
        {crumbs(detail.title)}
        <div className="case-header-row">
          <div className="case-header-text">
            <h1 className="doc-title">{detail.title}</h1>
            <p className="case-subject">{t.caseSubject(supplier, product)}</p>
            <PeriodLine detail={detail} busy={busy} run={run} onSave={onPeriod} />
            <p className="muted compact" role="status">
              {message ??
                (analysed ? t.caseAnalyzedAt(new Date(detail.analyzed_at!).toLocaleString()) : t.caseNeverAnalyzed)}
            </p>
          </div>
          <div className="case-header-actions">
            <button type="button" onClick={onAnalyze} disabled={busy !== null || detail.documents.length === 0}>
              {busy === "analyze" ? t.caseAnalyzing : analysed ? t.caseAnalyzeAgain : t.caseAnalyze}
            </button>
            {reportButtons}
          </div>
        </div>
      </header>

      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}

      <ArchivedNotice detail={detail} busy={busy} onRestore={onRestore} />

      <section className={`next-step next-step-${detail.next_step}`} aria-labelledby="next-step-heading" data-testid="next-step">
        <div>
          <h2 id="next-step-heading">{t.caseNextStepTitle}: {t.nextStepLabels[detail.next_step]}</h2>
          {detail.next_step === "waiting_for_info" && (
            <p className="compact next-step-waiting-line">
              {t.waitingLine(
                detail.supplier?.legal_name ?? null,
                detail.waiting_rules,
                detail.waiting_asked_at ? formatMoment(detail.waiting_asked_at, locale) : null,
              )}
              {!detail.waiting_asked_at && detail.supplier && (
                <>
                  {" "}
                  <Link href={`/checklist?supplier=${detail.supplier.id}`}>{t.waitingAskLink}</Link>
                </>
              )}
            </p>
          )}
          <p className="compact">{t.nextStepHints[detail.next_step]}</p>
        </div>
        <button
          type="button"
          className={detail.next_step === "analyse" ? undefined : "secondary"}
          disabled={busy !== null}
          onClick={nextAction[detail.next_step]}
        >
          {t.nextStepActions[detail.next_step]}
        </button>
      </section>

      <div className="case-layout">
        <div className="case-main">
          <div className="tabs case-tabs" role="tablist" aria-label={t.caseTabsLabel}>
            {TABS.map((id) => (
              <button
                key={id}
                ref={(el) => {
                  tabRefs.current[id] = el;
                }}
                type="button"
                role="tab"
                id={`tab-${id}`}
                aria-selected={tab === id}
                aria-controls={`panel-${id}`}
                tabIndex={tab === id ? 0 : -1}
                className={tab === id ? "tab active" : "tab"}
                onClick={() => chooseTab(id)}
                onKeyDown={onTabKey}
              >
                {tabLabels[id]}
              </button>
            ))}
          </div>

          <div {...panel("flags")}>
            <div className="card">
              <FlagList flags={detail.flags} analyzed={analysed} busy={busy !== null} onDecide={onFlagDecision} />
            </div>
          </div>

          <div {...panel("who")}>
            <section className="card" aria-labelledby="picture-heading">
              <h2 id="picture-heading">{t.caseTabWho}</h2>
              <p className="note compact">{t.pictureIntro}</p>
              <WhoSaysWhat claims={detail.claims} documents={detail.documents} />
            </section>
          </div>

          <div {...panel("summary")}>
            <NarrativePanel workspaceId={ws} caseId={caseId} analyzed={analysed} analyzedAt={detail.analyzed_at} />
            {/* Practice session: people look for the report after reading the summary. */}
            <section className="card">
              <div className="actions top">{reportButtons}</div>
              <p className="note compact">{t.reportHint}</p>
            </section>
          </div>

          <div {...panel("names")}>
            <MentionList
              title={t.needsReviewTitle}
              intro={t.needsReviewIntro}
              items={detail.needs_review}
              testId="needs-review"
            />
            <section className="card" aria-labelledby="matches-heading">
              <h2 id="matches-heading">{t.matchesTitle}</h2>
              <p className="note compact">{t.matchesIntro}</p>
              {detail.matches.length === 0 ? (
                <p>{t.matchesEmpty}</p>
              ) : (
                <div className="scroll">
                  <table className="grid small" data-testid="matches">
                    <thead>
                      <tr>
                        <th>{t.matchColMention}</th>
                        <th>{t.matchColRecord}</th>
                        <th>{t.matchColHow}</th>
                        <th>{t.matchColScore}</th>
                        <th>{t.matchColStatus}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.matches.map((m) => (
                        <tr key={m.id}>
                          <td>
                            <div>“{m.mention_text}”</div>
                            <div className="muted">
                              {fieldLabel(t, m.mention_field)} · {m.document_name} · {t.reviewPage(m.page_number)}
                            </div>
                          </td>
                          <td>
                            <div>{m.entity.code}</div>
                            <div className="muted">{m.entity.label}</div>
                          </td>
                          <td>
                            {t.matchMethods[m.method] ?? m.method}
                            {typeof m.features.difference === "string" && (
                              <div className="note-inline">{m.features.difference}</div>
                            )}
                          </td>
                          <td>{m.score}</td>
                          <td>
                            <span className={`pill ${MATCH_PILL[m.status]}`}>{t.matchStatuses[m.status]}</span>
                            {m.decided_by && (
                              <div className="muted">
                                {m.decided_by === "system" ? t.matchBySystem : t.matchBy(m.decided_by)}
                              </div>
                            )}
                            {m.status === "pending" && (
                              <div className="row-actions">
                                <button
                                  type="button"
                                  className="small-btn"
                                  disabled={busy !== null}
                                  onClick={() => onDecide(m, "confirm")}
                                >
                                  {t.matchConfirm}
                                </button>
                                <button
                                  type="button"
                                  className="small-btn secondary"
                                  disabled={busy !== null}
                                  onClick={() => onDecide(m, "reject")}
                                >
                                  {t.matchReject}
                                </button>
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
            <MentionList title={t.unmatchedTitle} intro={t.unmatchedIntro} items={detail.unmatched} testId="unmatched" />
            <SetAsideList items={detail.set_aside} />
          </div>

          <div {...panel("conclusion")}>
            <ConclusionPanel workspaceId={ws} detail={detail} onSaved={setDetail} />
          </div>
        </div>

        <aside className="case-side stack">
          <DimensionList dimensions={detail.dimensions} />
          <section className="card" aria-labelledby="case-docs-heading">
            <h2 id="case-docs-heading">{t.caseDocsTitle}</h2>
            {detail.documents.length === 0 ? (
              <p>{t.caseNoDocs}</p>
            ) : (
              <ul className="plain-list case-docs">
                {detail.documents.map((d) => (
                  <li key={d.id}>
                    <Link href={`/documents/${d.id}`}>{d.file_name}</Link>
                    <div className="muted">
                      {t.docTypes[d.doc_type]} · {t.pageCount(d.page_count)}
                      {d.pending_count > 0 && (
                        <span className="pill pill-warn spaced">
                          {d.pending_count} {t.reviewStatuses.pending.toLowerCase()}
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      className="linklike small"
                      disabled={busy !== null}
                      onClick={() => onDetach(d.id)}
                    >
                      {t.caseDetach}
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {free.length === 0 ? (
              <p className="note compact">{t.caseNoFreeDocs}</p>
            ) : (
              <div className="inline-form">
                <label className="sr-only" htmlFor="attach-select">
                  {t.caseAttachLabel}
                </label>
                <select id="attach-select" value={attachId} onChange={(e) => setAttachId(e.target.value)}>
                  <option value="">{t.caseAttachPick}</option>
                  {free.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.file_name}
                    </option>
                  ))}
                </select>
                <button type="button" disabled={!attachId || busy !== null} onClick={onAttach}>
                  {t.caseAttach}
                </button>
              </div>
            )}
          </section>
          {detail.supplier && (
            <section className="card" aria-labelledby="case-checklist-heading">
              <h2 id="case-checklist-heading">{t.caseChecklistTitle}</h2>
              <p className="muted compact">{t.caseChecklistBody(detail.supplier.legal_name)}</p>
              <Link href={`/checklist?supplier=${encodeURIComponent(detail.supplier.id)}`}>{t.caseChecklistLink}</Link>
            </section>
          )}
          <ManageCard detail={detail} busy={busy} onArchive={onArchive} onDelete={onDelete} />
        </aside>
      </div>
    </div>
  );
}
