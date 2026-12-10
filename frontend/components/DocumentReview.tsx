"use client";

// Review the fields read from one document.
// Left: a progress bar, then every extracted field as a row that opens. Only the
// open field shows its details and the Confirm / Correct / Reject buttons, so the
// list is not a wall of buttons. After a decision the next unchecked field opens.
// Right: the page text, with the exact text each field came from highlighted.
// Page text is untrusted: React renders it as plain text (never as HTML).

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Badge, Breadcrumbs } from "@/components/ui";
import {
  downloadDocumentFile,
  getDocument,
  reviewExtraction,
  type DocumentDetail,
  type Extraction,
  type ReviewAction,
} from "@/lib/api";
import type { Copy } from "@/lib/copy";
import { useLocale, useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

const STATUS_PILL: Record<Extraction["review_status"], string> = {
  pending: "pill-idle",
  confirmed: "pill-ok",
  corrected: "pill-ok",
  rejected: "pill-high",
};

function fieldLabel(t: Copy, name: string): string {
  return t.fieldLabels[name] ?? name;
}

/** The first unchecked field after `fromId` in list order, wrapping round; null when none is left. */
function nextPending(fields: Extraction[], fromId: string | null): Extraction | null {
  const start = fields.findIndex((f) => f.id === fromId);
  for (let step = 1; step <= fields.length; step++) {
    const f = fields[(start + step) % fields.length];
    if (f.review_status === "pending") return f;
  }
  return null;
}

/** Split a page's text into plain and highlighted pieces, one piece per field span. */
function PageText({
  text,
  fields,
  selectedId,
  onSelect,
}: {
  text: string;
  fields: Extraction[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const t = useT();
  const pieces: React.ReactNode[] = [];
  let cursor = 0;
  const sorted = [...fields].sort((a, b) => a.span_start - b.span_start);
  for (const f of sorted) {
    if (f.span_start < cursor) continue; // overlapping span: skip (does not happen with our layouts)
    pieces.push(text.slice(cursor, f.span_start));
    pieces.push(
      <mark
        key={f.id}
        id={`span-${f.id}`}
        className={f.id === selectedId ? "span-active" : "span"}
        onClick={() => onSelect(f.id)}
        title={fieldLabel(t, f.field_name)}
      >
        {text.slice(f.span_start, f.span_end)}
      </mark>,
    );
    cursor = f.span_end;
  }
  pieces.push(text.slice(cursor));
  return (
    <pre className="page-text" data-testid="page-text">
      {pieces}
    </pre>
  );
}

// focusField: an extraction id to select on load (links from a flag's evidence).
export default function DocumentReview({ documentId, focusField }: { documentId: string; focusField?: string }) {
  const t = useT();
  const { workspace, error: workspaceError } = useWorkspace();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<{ id: string; value: string } | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The open field, read by the loader below without making it reload on every click.
  const selectedRef = useRef<string | null>(null);
  useEffect(() => {
    selectedRef.current = selectedId;
  }, [selectedId]);

  // Reload when the language changes: the reading notes come from the backend (D-041).
  const locale = useLocale();
  useEffect(() => {
    if (!workspace) return;
    let stale = false; // a newer load (other language) started: ignore this answer
    getDocument(workspace.id, documentId)
      .then((loaded) => {
        if (stale) return;
        setDoc(loaded);
        const focused = loaded.extractions.find((e) => e.id === focusField);
        if (focused) {
          setSelectedId(focused.id);
          setPage(focused.page_number);
          requestAnimationFrame(() =>
            document.getElementById(`span-${focused.id}`)?.scrollIntoView({ block: "center" }),
          );
        } else {
          // Open the first unchecked field (no scrolling), unless one is open already
          // (a reload after the language changed keeps it).
          const current = selectedRef.current;
          if (!current || !loaded.extractions.some((e) => e.id === current)) {
            const first = loaded.extractions.find((e) => e.review_status === "pending");
            setSelectedId(first?.id ?? null);
            if (first) setPage(first.page_number);
          }
        }
      })
      .catch((err) => !stale && setError(errorText(err)));
    return () => {
      stale = true;
    };
  }, [workspace, documentId, focusField, locale]);

  function select(field: Extraction, scroll = true) {
    setSelectedId(field.id);
    setPage(field.page_number);
    setEditing(null);
    if (!scroll) return;
    // Wait for the page to render, then bring the field and its highlighted text into view.
    requestAnimationFrame(() => {
      document.getElementById(`field-${field.id}`)?.scrollIntoView({ block: "nearest" });
      document.getElementById(`span-${field.id}`)?.scrollIntoView({ block: "nearest" });
    });
  }

  async function decide(field: Extraction, action: ReviewAction, value?: string) {
    if (!workspace || !doc) return;
    setBusyId(field.id);
    setError(null);
    try {
      const updated = await reviewExtraction(workspace.id, field.id, action, value);
      const extractions = doc.extractions.map((e) => (e.id === updated.id ? updated : e));
      setDoc({ ...doc, extractions });
      setEditing(null);
      // Move on to the next unchecked field, so a person can work down the list.
      const next = nextPending(extractions, field.id);
      if (next) select(next);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusyId(null);
    }
  }

  // The browser tab names the file.
  const fileName = doc?.file_name;
  useEffect(() => {
    if (fileName) document.title = `${fileName} · ${t.appName}`;
  }, [fileName, t.appName]);

  // In a case: "Cases / Case 2 / file.pdf"; otherwise "Documents / file.pdf".
  const crumbs = (current?: string) => (
    <Breadcrumbs
      label={t.breadcrumbLabel}
      items={
        doc?.case_id && doc.case_title
          ? [
              { href: "/cases", label: t.navCases },
              { href: `/cases/${doc.case_id}`, label: doc.case_title },
            ]
          : [{ href: "/documents", label: t.navDocuments }]
      }
      current={current}
    />
  );

  if (workspace === undefined || (!doc && !error && !workspaceError)) {
    return (
      <>
        {crumbs()}
        <p>{t.checking}</p>
      </>
    );
  }
  const shownError = error ?? workspaceError;
  if (!doc || !workspace) {
    return (
      <>
        {crumbs()}
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      </>
    );
  }

  const total = doc.extractions.length;
  const done = doc.extractions.filter((e) => e.review_status !== "pending").length;
  const selected = doc.extractions.find((e) => e.id === selectedId) ?? null;
  const upNext = nextPending(doc.extractions, selectedId);
  const currentPage = doc.pages.find((p) => p.page_number === page) ?? doc.pages[0];

  return (
    <div className="stack">
      <header>
        {crumbs(doc.file_name)}
        <div className="page-header doc-header">
          <div>
            <h1 className="doc-title">{doc.file_name}</h1>
            <p className="tagline compact">
              {t.docTypes[doc.doc_type]} ({doc.doc_type_source === "user" ? t.docTypeChosen : t.docTypeDetected})
              {" · "}
              {t.pageCount(doc.page_count)}
              {" · "}
              <button
                type="button"
                className="linklike"
                onClick={() =>
                  downloadDocumentFile(workspace.id, doc.id, doc.file_name).catch((err) => setError(errorText(err)))
                }
              >
                {t.reviewDownload}
              </button>
            </p>
          </div>
          <div className="page-header-actions">
            {doc.case_id && (
              <Link href={`/cases/${doc.case_id}#names`} className="button-link secondary">
                {t.reviewBackToCase}
              </Link>
            )}
            <Link href="/documents" className="button-link secondary">
              {t.docUploadAnother}
            </Link>
          </div>
        </div>
        {doc.status === "no_text" && <p className="alert">{t.docNoText}</p>}
      </header>

      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}

      <div className="review-layout">
        <section className="card" aria-labelledby="fields-heading">
          <h2 id="fields-heading">{t.reviewFieldsTitle}</h2>
          {total === 0 ? (
            <p>{t.reviewNoFields}</p>
          ) : (
            <>
              <div className="review-progress" data-testid="review-progress">
                <div className="review-progress-text">
                  <strong>{t.reviewProgress(done, total)}</strong>
                  {upNext ? (
                    upNext.id !== selectedId && (
                      <button type="button" className="secondary small-btn" onClick={() => select(upNext)}>
                        {t.reviewNextField}
                      </button>
                    )
                  ) : (
                    <span className="ok-text">
                      {doc.case_id ? t.reviewAllDoneCase : t.reviewAllDone}
                    </span>
                  )}
                </div>
                <div
                  className="progress"
                  role="progressbar"
                  aria-label={t.reviewProgress(done, total)}
                  aria-valuemin={0}
                  aria-valuemax={total}
                  aria-valuenow={done}
                >
                  <span style={{ width: `${(done / total) * 100}%` }} />
                </div>
              </div>
              <p className="muted compact">{t.reviewIntro}</p>

              <ul className="field-list" data-testid="fields">
                {doc.extractions.map((f) => {
                  const open = f.id === selected?.id;
                  const label = fieldLabel(t, f.field_name);
                  return (
                    <li
                      key={f.id}
                      id={`field-${f.id}`}
                      className={`field-item${open ? " open" : ""}`}
                      data-field={f.field_name}
                    >
                      <button
                        type="button"
                        className="field-head"
                        aria-expanded={open}
                        aria-controls={`field-body-${f.id}`}
                        onClick={() => (open ? setSelectedId(null) : select(f))}
                      >
                        <span className="field-name">{label}</span>
                        <span className="field-value">
                          {f.value ?? <em className="bad-text">{t.reviewNotUnderstood}</em>}
                        </span>
                        <span className="field-tags">
                          {f.low_confidence && f.review_status === "pending" && (
                            <Badge tone="medium">{t.reviewLowBadge}</Badge>
                          )}
                          <span className={`pill ${STATUS_PILL[f.review_status]}`}>
                            {t.reviewStatuses[f.review_status]}
                          </span>
                        </span>
                      </button>

                      {open && (
                        <div className="field-body" id={`field-body-${f.id}`}>
                          <dl className="field-facts">
                            <dt>{t.reviewFoundAs}</dt>
                            <dd>
                              “{f.raw_value}” · {t.reviewPage(f.page_number)}
                              {f.review_status === "corrected" && (
                                <div className="muted">{t.reviewWas(f.normalized_value ?? f.raw_value)}</div>
                              )}
                            </dd>
                            <dt>{t.reviewConfidence}</dt>
                            <dd>
                              <span className={f.low_confidence ? "warn-text" : undefined}>
                                {f.low_confidence ? t.reviewConfidenceLow : t.reviewConfidenceHigh}
                              </span>{" "}
                              <span className="muted">
                                ({Number(f.confidence).toFixed(2)}) {f.confidence_reason}
                              </span>
                            </dd>
                          </dl>

                          {editing?.id === f.id ? (
                            <form
                              className="inline-form"
                              onSubmit={(e) => {
                                e.preventDefault();
                                decide(f, "correct", editing.value);
                              }}
                            >
                              <input
                                aria-label={t.reviewCorrectLabel(label)}
                                value={editing.value}
                                autoFocus
                                onChange={(e) => setEditing({ id: f.id, value: e.target.value })}
                              />
                              <button type="submit" disabled={busyId === f.id || !editing.value.trim()}>
                                {t.reviewSave}
                              </button>
                              <button type="button" className="secondary" onClick={() => setEditing(null)}>
                                {t.reviewCancel}
                              </button>
                            </form>
                          ) : (
                            <div className="row-actions">
                              <button
                                type="button"
                                disabled={busyId === f.id || f.value === null || f.review_status === "confirmed"}
                                onClick={() => decide(f, "confirm")}
                              >
                                {t.reviewConfirm}
                              </button>
                              <button
                                type="button"
                                className="secondary"
                                disabled={busyId === f.id}
                                onClick={() => setEditing({ id: f.id, value: f.value ?? f.raw_value })}
                              >
                                {t.reviewCorrect}
                              </button>
                              <button
                                type="button"
                                className="secondary"
                                disabled={busyId === f.id || f.review_status === "rejected"}
                                onClick={() => decide(f, "reject")}
                              >
                                {t.reviewReject}
                              </button>
                            </div>
                          )}
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </section>

        <section className="card page-panel" aria-labelledby="page-heading">
          <h2 id="page-heading">{t.reviewPageTitle}</h2>
          {doc.pages.length > 1 && (
            <div className="tabs" role="tablist">
              {doc.pages.map((p) => (
                <button
                  key={p.page_number}
                  type="button"
                  role="tab"
                  aria-selected={p.page_number === currentPage.page_number}
                  className={p.page_number === currentPage.page_number ? "tab active" : "tab"}
                  onClick={() => setPage(p.page_number)}
                >
                  {t.reviewPage(p.page_number)}
                </button>
              ))}
            </div>
          )}
          <p className="muted">{t.reviewPageHint}</p>
          <PageText
            text={currentPage.text}
            fields={doc.extractions.filter((e) => e.page_number === currentPage.page_number)}
            selectedId={selectedId}
            onSelect={(id) => {
              const field = doc.extractions.find((e) => e.id === id);
              if (field) select(field);
            }}
          />
        </section>
      </div>
    </div>
  );
}
