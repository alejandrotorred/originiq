"use client";

// The Documents screen: upload a PDF, then the list of documents already uploaded.
// All checks and extraction happen in the backend; this screen shows the result.

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { Badge, EmptyState, PageHeader } from "@/components/ui";
import { listDocuments, uploadDocument, type DocType, type DocumentSummary } from "@/lib/api";
import { copy } from "@/lib/copy";
import { useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";

const DOC_TYPES = Object.keys(copy.en.docTypes) as DocType[];

export default function DocumentsPanel() {
  const t = useT();
  const router = useRouter();
  const { workspace, error: workspaceError } = useWorkspace();
  const [documents, setDocuments] = useState<DocumentSummary[] | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [docType, setDocType] = useState<DocType | "">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const formRef = useRef<HTMLFormElement>(null);

  const refresh = useCallback((workspaceId: string) => {
    listDocuments(workspaceId)
      .then(setDocuments)
      .catch((err) => setError(errorText(err)));
  }, []);

  useEffect(() => {
    if (workspace) refresh(workspace.id);
  }, [workspace, refresh]);

  async function onUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!workspace || !file) return;
    setBusy(true);
    setError(null);
    try {
      // The same file uploaded twice returns the existing document; either way,
      // go straight to its review screen.
      const doc = await uploadDocument(workspace.id, file, docType || undefined);
      // Practice session bug: the form kept "Uploading…" and the old file, and
      // Next.js keeps this screen's state when you come Back. Reset it first.
      formRef.current?.reset();
      setFile(null);
      setDocType("");
      setBusy(false);
      router.push(`/documents/${doc.id}`);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  const header = <PageHeader title={t.documentsTitle} lead={t.documentsIntro} />;
  if (workspace === undefined) {
    return (
      <>
        {header}
        <p>{t.checking}</p>
      </>
    );
  }
  const shownError = error ?? workspaceError;

  return (
    <div className="stack">
      <div>{header}</div>
      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}
      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && (
        <form className="card upload" onSubmit={onUpload} ref={formRef}>
          <label className="field upload-zone">
            <span>{t.docFileLabel}</span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <div className="upload-side">
            <label className="field">
              <span>{t.docTypeLabel}</span>
              <select value={docType} onChange={(e) => setDocType(e.target.value as DocType | "")}>
                <option value="">{t.docTypeAuto}</option>
                {DOC_TYPES.map((d) => (
                  <option key={d} value={d}>
                    {t.docTypes[d]}
                  </option>
                ))}
              </select>
            </label>
            <button type="submit" disabled={!file || busy}>
              {busy ? t.docUploading : t.docUpload}
            </button>
          </div>
          <p className="note compact upload-hint">{t.docDemoHint}</p>
        </form>
      )}

      {workspace && documents && (
        <section className="card" aria-labelledby="doc-list-heading">
          <h2 id="doc-list-heading">{t.docListTitle}</h2>
          {documents.length === 0 ? (
            <EmptyState title={t.docListEmpty}>{t.docDemoHint}</EmptyState>
          ) : (
            <div className="scroll">
              <table className="grid" data-testid="documents">
                <thead>
                  <tr>
                    <th>{t.docColFile}</th>
                    <th>{t.docColType}</th>
                    <th className="num">{t.docColPages}</th>
                    <th className="num">{t.docColFields}</th>
                    <th>{t.docColToReview}</th>
                    <th>{t.docColUploaded}</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <Link href={`/documents/${d.id}`} className="case-list-title">
                          {d.file_name}
                        </Link>
                        {d.status === "no_text" && <div className="note-inline">{t.docNoText}</div>}
                      </td>
                      <td>{t.docTypes[d.doc_type]}</td>
                      <td className="num">{d.page_count}</td>
                      <td className="num">{d.field_count}</td>
                      <td>
                        <div className="badge-row">
                          {d.pending_count === 0 ? (
                            <Badge tone="ok">{t.docAllChecked}</Badge>
                          ) : (
                            <Badge tone="low">{d.pending_count} {t.reviewStatuses.pending.toLowerCase()}</Badge>
                          )}
                          {d.low_confidence_count > 0 && (
                            <Badge tone="medium">
                              {d.low_confidence_count} {t.reviewNeedsAttention}
                            </Badge>
                          )}
                        </div>
                      </td>
                      <td className="muted">{new Date(d.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
