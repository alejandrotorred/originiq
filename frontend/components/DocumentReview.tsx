"use client";

// Review the fields read from one document.
// Left: every extracted field with its confidence and review buttons.
// Right: the page text, with the exact text each field came from highlighted.
// Page text is untrusted: React renders it as plain text (never as HTML).

import Link from "next/link";
import { useEffect, useState } from "react";
import { Breadcrumbs } from "@/components/ui";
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
  confirmed: "pill-good",
  corrected: "pill-good",
  rejected: "pill-bad",
};

function fieldLabel(t: Copy, name: string): string {
  return t.fieldLabels[name] ?? name;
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
        }
      })
      .catch((err) => !stale && setError(errorText(err)));
    return () => {
      stale = true;
    };
  }, [workspace, documentId, focusField, locale]);

  function select(field: Extraction) {
    setSelectedId(field.id);
    setPage(field.page_number);
    // Wait for the page to render, then bring the highlighted text into view.
    requestAnimationFrame(() =>
      document.getElementById(`span-${field.id}`)?.scrollIntoView({ block: "nearest" }),
    );
  }

  async function decide(field: Extraction, action: ReviewAction, value?: string) {
    if (!workspace || !doc) return;
    setBusyId(field.id);
    setError(null);
    try {
      const updated = await reviewExtraction(workspace.id, field.id, action, value);
      setDoc({ ...doc, extractions: doc.extractions.map((e) => (e.id === updated.id ? updated : e)) });
      setEditing(null);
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

  const crumbs = (current?: string) => (
    <Breadcrumbs label={t.breadcrumbLabel} items={[{ href: "/documents", label: t.navDocuments }]} current={current} />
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

  const pending = doc.extractions.filter((e) => e.review_status === "pending");
  const lowCount = pending.filter((e) => e.low_confidence).length;
  const currentPage = doc.pages.find((p) => p.page_number === page) ?? doc.pages[0];

  return (
    <div className="stack">
      <header>
        {crumbs(doc.file_name)}
        <div className="page-header doc-header">
          <h1 className="doc-title">{doc.file_name}</h1>
          <div className="page-header-actions">
            <Link href="/documents" className="button-link secondary">
              {t.docUploadAnother}
            </Link>
          </div>
        </div>
        {doc.case_id && (
          <p className="compact">
            <Link href={`/cases/${doc.case_id}`}>{t.docOpenCase}</Link>
          </p>
        )}
        <p className="tagline compact">
          {t.docTypes[doc.doc_type]} ({doc.doc_type_source === "user" ? t.docTypeChosen : t.docTypeDetected})
          {" · "}
          {t.pageCount(doc.page_count)}
          {" · "}
          <span data-testid="review-summary">
            {t.reviewSummary(doc.extractions.length, pending.length, lowCount)}
          </span>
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
        <p className="note compact">{t.reviewIntro}</p>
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
          {doc.extractions.length === 0 ? (
            <p>{t.reviewNoFields}</p>
          ) : (
            <table className="grid small" data-testid="fields">
              <thead>
                <tr>
                  <th>{t.reviewColField}</th>
                  <th>{t.reviewColValue}</th>
                  <th>{t.reviewColConfidence}</th>
                  <th>{t.reviewColStatus}</th>
                </tr>
              </thead>
              <tbody>
                {doc.extractions.map((f) => (
                  <tr
                    key={f.id}
                    className={`field-row${f.id === selectedId ? " selected" : ""}`}
                    onClick={() => select(f)}
                    data-field={f.field_name}
                  >
                    <td>
                      <strong>{fieldLabel(t, f.field_name)}</strong>
                      <div className="muted">
                        {t.reviewPage(f.page_number)} · “{f.raw_value}”
                      </div>
                    </td>
                    <td>
                      {f.value ?? <em className="bad-text">{t.reviewNotUnderstood}</em>}
                      {f.review_status === "corrected" && (
                        <div className="muted">{t.reviewWas(f.normalized_value ?? f.raw_value)}</div>
                      )}
                    </td>
                    <td>
                      <span
                        className={`pill ${f.low_confidence ? "pill-warn" : "pill-good"}`}
                        title={f.confidence_reason}
                      >
                        {Number(f.confidence).toFixed(2)}
                      </span>
                      <div className="muted reason">{f.confidence_reason}</div>
                    </td>
                    <td onClick={(e) => e.stopPropagation()}>
                      <span className={`pill ${STATUS_PILL[f.review_status]}`}>
                        {t.reviewStatuses[f.review_status]}
                      </span>
                      {editing?.id === f.id ? (
                        <form
                          className="inline-form"
                          onSubmit={(e) => {
                            e.preventDefault();
                            decide(f, "correct", editing.value);
                          }}
                        >
                          <input
                            aria-label={t.reviewCorrectLabel(fieldLabel(t, f.field_name))}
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
                            className="small-btn"
                            disabled={busyId === f.id || f.value === null || f.review_status === "confirmed"}
                            onClick={() => decide(f, "confirm")}
                          >
                            {t.reviewConfirm}
                          </button>
                          <button
                            type="button"
                            className="small-btn secondary"
                            disabled={busyId === f.id}
                            onClick={() => {
                              select(f);
                              setEditing({ id: f.id, value: f.value ?? f.raw_value });
                            }}
                          >
                            {t.reviewCorrect}
                          </button>
                          <button
                            type="button"
                            className="small-btn secondary"
                            disabled={busyId === f.id || f.review_status === "rejected"}
                            onClick={() => decide(f, "reject")}
                          >
                            {t.reviewReject}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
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
