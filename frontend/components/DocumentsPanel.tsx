"use client";

// Upload a PDF and list the documents already uploaded.
// All checks and extraction happen in the backend; this screen shows the result.

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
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
      router.push(`/documents/${doc.id}`);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  if (workspace === undefined) return <p>{t.checking}</p>;
  const shownError = error ?? workspaceError;

  return (
    <div className="stack">
      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}
      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && (
        <form className="card" onSubmit={onUpload}>
          <label className="field">
            <span>{t.docFileLabel}</span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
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
          <p className="note">{t.docDemoHint}</p>
        </form>
      )}

      {workspace && documents && (
        <section className="card" aria-labelledby="doc-list-heading">
          <h2 id="doc-list-heading">{t.docListTitle}</h2>
          {documents.length === 0 ? (
            <p>{t.docListEmpty}</p>
          ) : (
            <div className="scroll">
              <table className="grid" data-testid="documents">
                <thead>
                  <tr>
                    <th>{t.docColFile}</th>
                    <th>{t.docColType}</th>
                    <th>{t.docColPages}</th>
                    <th>{t.docColFields}</th>
                    <th>{t.docColToReview}</th>
                    <th>{t.docColUploaded}</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <Link href={`/documents/${d.id}`}>{d.file_name}</Link>
                        {d.status === "no_text" && <div className="note-inline">{t.docNoText}</div>}
                      </td>
                      <td>{t.docTypes[d.doc_type]}</td>
                      <td>{d.page_count}</td>
                      <td>{d.field_count}</td>
                      <td>
                        {d.pending_count}
                        {d.low_confidence_count > 0 && (
                          <span className="pill pill-warn spaced">
                            {d.low_confidence_count} {t.reviewNeedsAttention}
                          </span>
                        )}
                      </td>
                      <td>{new Date(d.created_at).toLocaleString()}</td>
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
