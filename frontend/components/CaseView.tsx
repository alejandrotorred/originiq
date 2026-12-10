"use client";

// One investigation case:
//  1. its documents (attach / detach),
//  2. the Analyse button (match mentions + rebuild the origin statements),
//  3. match candidates with Confirm / Reject,
//  4. mentions with no match, and fields that must be reviewed first,
//  5. the "origin picture": every statement side by side, grouped by kind, with its source,
//  6. the dashboard (dimensions + flags, see CaseDashboard),
//  7. the case summary that cites its evidence (see NarrativePanel),
//  8. links to the printable case report (served as HTML by the backend).
// The backend does all the work; this screen only shows results and sends decisions.

import Link from "next/link";
import { useEffect, useState } from "react";
import CaseDashboard from "@/components/CaseDashboard";
import ConclusionPanel from "@/components/ConclusionPanel";
import NarrativePanel from "@/components/NarrativePanel";
import { Breadcrumbs } from "@/components/ui";
import {
  analyzeCase,
  attachDocument,
  downloadCaseReport,
  openCaseReport,
  decideFlag,
  decideMatch,
  detachDocument,
  getCase,
  listDocuments,
  type CaseDetail,
  type Claim,
  type ClaimType,
  type DocumentSummary,
  type Flag,
  type FlagDecision,
  type Match,
  type Mention,
  type SetAside,
  type SourceRef,
} from "@/lib/api";
import type { Copy } from "@/lib/copy";
import { useLocale, useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

// Columns of the origin picture, in reading order.
const PICTURE_COLUMNS: ClaimType[] = [
  "hq_country",
  "operating_country",
  "ship_from_country",
  "manufacturing_country",
  "declared_origin",
  "manufacturer",
];

const MATCH_PILL: Record<Match["status"], string> = {
  pending: "pill-warn",
  confirmed: "pill-good",
  rejected: "pill-bad",
};

function fieldLabel(t: Copy, name: string): string {
  return t.fieldLabels[name] ?? name;
}

function SourceLink({ source }: { source: SourceRef }) {
  const t = useT();
  if (source.document_id) {
    return <Link href={`/documents/${source.document_id}`}>{source.label}</Link>;
  }
  return (
    <span>
      {source.label} <span className="muted">({t.masterData})</span>
    </span>
  );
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

// Preferential and non-preferential origin are different questions (D-048).
function OriginKind({ claim }: { claim: Claim }) {
  const t = useT();
  if (claim.claim_type !== "declared_origin" || !claim.origin_kind) return null;
  const label = t.originKinds[claim.origin_kind] ?? claim.origin_kind;
  if (claim.origin_kind === "not_stated") return <span className="muted small spaced">{label}</span>;
  const agreement = claim.origin_kind === "preferential" && claim.preference_agreement;
  return (
    <span className="pill spaced" data-testid="origin-kind">
      {agreement ? `${label} · ${claim.preference_agreement}` : label}
    </span>
  );
}

function ClaimCard({ claim }: { claim: Claim }) {
  const t = useT();
  // evidence[0] is the claim's own source; the rest compare it with other statements.
  const others = claim.evidence.slice(1);
  return (
    <div className="claim" data-testid="claim">
      <div className="claim-value">
        {claim.value}
        <OriginKind claim={claim} />
      </div>
      {claim.value_as_printed && claim.value_as_printed !== claim.value && (
        <div className="muted">“{claim.value_as_printed}”</div>
      )}
      <div className="muted">{t.pictureBy(claim.asserted_by, claim.asserted_on)}</div>
      <div className="claim-source">
        <SourceLink source={claim.source} />
      </div>
      {others.map((ev, i) => (
        <div key={i} className={ev.relation === "contradicts" ? "bad-text small" : "muted"}>
          {ev.relation === "contradicts"
            ? t.pictureContradicts(ev.source.label)
            : t.pictureSupports(ev.source.label)}
        </div>
      ))}
    </div>
  );
}

function OriginPicture({ claims }: { claims: Claim[] }) {
  const t = useT();
  if (claims.length === 0) return <p>{t.pictureEmpty}</p>;
  return (
    <div className="picture" data-testid="origin-picture">
      {PICTURE_COLUMNS.map((type) => {
        const column = claims.filter((c) => c.claim_type === type);
        // Only statements of the same kind are linked as contradicting (D-048).
        const conflict = column.some((c) => c.evidence.some((ev) => ev.relation === "contradicts"));
        const kinds = column.some((c) => c.origin_kind === "preferential");
        return (
          <div key={type} className="picture-col" data-claim-type={type}>
            <h3>
              {t.claimLabels[type]}
              {conflict && <span className="pill pill-bad spaced">{t.pictureConflict}</span>}
            </h3>
            {kinds && <p className="note compact">{t.pictureKindsNote}</p>}
            {column.length === 0 ? (
              <p className="muted">{t.pictureMissing}</p>
            ) : (
              column.map((c) => <ClaimCard key={c.id} claim={c} />)
            )}
          </div>
        );
      })}
    </div>
  );
}

export default function CaseView({ caseId }: { caseId: string }) {
  const t = useT();
  const { workspace, error: workspaceError } = useWorkspace();
  const [detail, setDetail] = useState<CaseDetail | null>(null);
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [attachId, setAttachId] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  /** Run one action; show its error, keep the screen in sync with the server. */
  async function run(key: string, action: () => Promise<void>) {
    setBusy(key);
    setError(null);
    setMessage(null);
    try {
      await action();
    } catch (err) {
      setError(errorText(err));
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

  return (
    <div className="stack">
      <header>
        {crumbs(detail.title)}
        <h1 className="doc-title">{detail.title}</h1>
        <p className="note compact">{t.caseSubject(supplier, product)}</p>
      </header>

      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}

      <section className="card">
        <div className="actions top">
          <button type="button" onClick={onAnalyze} disabled={busy !== null || detail.documents.length === 0}>
            {busy === "analyze" ? t.caseAnalyzing : t.caseAnalyze}
          </button>
          <span className="note compact" role="status">
            {message ??
              (detail.analyzed_at
                ? t.caseAnalyzedAt(new Date(detail.analyzed_at).toLocaleString())
                : t.caseNeverAnalyzed)}
          </span>
        </div>
        <div className="actions">
          <button
            type="button"
            className="secondary"
            data-testid="report-link"
            onClick={() => openCaseReport(ws, caseId).catch((err) => setError(errorText(err)))}
          >
            {t.reportOpen}
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => downloadCaseReport(ws, caseId).catch((err) => setError(errorText(err)))}
          >
            {t.reportDownload}
          </button>
        </div>
        <p className="note compact">{t.reportHint}</p>
      </section>

      <CaseDashboard
        dimensions={detail.dimensions}
        flags={detail.flags}
        analyzed={detail.analyzed_at !== null}
        busy={busy !== null}
        onDecide={onFlagDecision}
      />

      <NarrativePanel
        workspaceId={ws}
        caseId={caseId}
        analyzed={detail.analyzed_at !== null}
        analyzedAt={detail.analyzed_at}
      />

      <section className="card" aria-labelledby="picture-heading">
        <h2 id="picture-heading">{t.pictureTitle}</h2>
        <p className="note compact">{t.pictureIntro}</p>
        <OriginPicture claims={detail.claims} />
      </section>

      <ConclusionPanel workspaceId={ws} detail={detail} onSaved={setDetail} />

      <MentionList
        title={t.needsReviewTitle}
        intro={t.needsReviewIntro}
        items={detail.needs_review}
        testId="needs-review"
      />

      <SetAsideList items={detail.set_aside} />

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

      <section className="card" aria-labelledby="case-docs-heading">
        <h2 id="case-docs-heading">{t.caseDocsTitle}</h2>
        {detail.documents.length === 0 ? (
          <p>{t.caseNoDocs}</p>
        ) : (
          <ul className="plain-list">
            {detail.documents.map((d) => (
              <li key={d.id}>
                <Link href={`/documents/${d.id}`}>{d.file_name}</Link>{" "}
                <span className="muted">
                  {t.docTypes[d.doc_type]} · {t.pageCount(d.page_count)}
                </span>
                {d.pending_count > 0 && (
                  <span className="pill pill-idle spaced">
                    {d.pending_count} {t.reviewStatuses.pending.toLowerCase()}
                  </span>
                )}
                <button
                  type="button"
                  className="small-btn secondary spaced"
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
    </div>
  );
}
