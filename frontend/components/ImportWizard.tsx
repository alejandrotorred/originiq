"use client";

// Import in four steps, shown as a step bar: upload -> match columns -> check
// rows -> save. All checks happen in the backend; this screen only shows what
// the API returns.
// Excel round trip (D-044): uploading the same file again shows what changes before
// saving, and "Download corrected file" gives the person's own file back, marked up.

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ApiError,
  commitImport,
  downloadCorrectedFile,
  listWorkspaces,
  submitMapping,
  uploadImport,
  type CommitResult,
  type ImportBatch,
  type ImportKind,
  type Workspace,
} from "@/lib/api";
import { Card } from "@/components/ui";
import { useT } from "@/lib/i18n";

/** Rows the save button would write: new ones plus changed ones. */
function toSave(batch: ImportBatch): number {
  const v = batch.validation;
  if (!v) return 0;
  return (v.new_rows ?? v.valid_rows) + v.updated_rows;
}

function errorText(err: unknown): string {
  if (err instanceof ApiError) {
    const problems = err.details?.problems;
    return Array.isArray(problems) ? `${err.message} ${problems.join(" ")}` : err.message;
  }
  return err instanceof Error ? err.message : String(err);
}

type Step = "upload" | "validate" | "commit" | "download";

/** The step bar: done steps, the current one (aria-current) and the ones still ahead. */
function Steps({ labels, current, label }: { labels: string[]; current: number; label: string }) {
  return (
    <ol className="steps" aria-label={label}>
      {labels.map((text, i) => (
        <li
          key={text}
          className={i < current ? "done" : i === current ? "current" : undefined}
          aria-current={i === current ? "step" : undefined}
        >
          <span className="steps-dot" aria-hidden="true">{i < current ? "✓" : i + 1}</span>
          {text}
        </li>
      ))}
    </ol>
  );
}

function shown(value: string | null, empty: string): string {
  return value == null || value === "" ? empty : value;
}

export default function ImportWizard() {
  const t = useT();
  const [workspace, setWorkspace] = useState<Workspace | null | undefined>(undefined);
  const [kind, setKind] = useState<ImportKind>("suppliers");
  const [file, setFile] = useState<File | null>(null);
  const [batch, setBatch] = useState<ImportBatch | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [result, setResult] = useState<CommitResult | null>(null);
  const [busy, setBusy] = useState<Step | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listWorkspaces()
      .then((list) => setWorkspace(list[0] ?? null))
      .catch((err) => {
        setWorkspace(null);
        setError(errorText(err));
      });
  }, []);

  async function run<T>(step: Step, action: () => Promise<T>) {
    setBusy(step);
    setError(null);
    try {
      return await action();
    } catch (err) {
      setError(errorText(err));
      return undefined;
    } finally {
      setBusy(null);
    }
  }

  async function onUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!workspace || !file) return;
    const uploaded = await run("upload", () => uploadImport(workspace.id, kind, file));
    if (uploaded) {
      setBatch(uploaded);
      setMapping(uploaded.mapping);
      setResult(null);
    }
  }

  async function onValidate() {
    if (!workspace || !batch) return;
    const validated = await run("validate", () => submitMapping(workspace.id, batch.id, mapping));
    if (validated) setBatch(validated);
  }

  async function onCommit() {
    if (!workspace || !batch) return;
    const committed = await run("commit", () => commitImport(workspace.id, batch.id));
    if (committed) setResult(committed);
  }

  async function onDownload() {
    if (!workspace || !batch) return;
    await run("download", () =>
      downloadCorrectedFile(workspace.id, batch.id, batch.file_name, t.importCorrectedSuffix),
    );
  }

  function reset() {
    setBatch(null);
    setFile(null);
    setMapping({});
    setResult(null);
    setError(null);
  }

  function changeMapping(field: string, column: string) {
    setMapping((current) => {
      const next = { ...current };
      if (column) next[field] = column;
      else delete next[field];
      return next;
    });
    // Mapping changed, so the old validation no longer applies.
    setBatch((b) => (b ? { ...b, validation: null } : b));
  }

  if (workspace === undefined) return <p>{t.checking}</p>;

  // Where the person is: 0 upload, 1 match columns, 2 check rows, 3 saved.
  const step = result ? 3 : batch?.validation ? 2 : batch ? 1 : 0;
  const missingRequired = batch ? batch.fields.filter((f) => f.required && !mapping[f.name]).length : 0;
  const v = batch?.validation ?? null;
  const resultStats = v
    ? [
        ...(v.new_rows !== null
          ? [
              { label: t.importNew, value: v.new_rows, tone: v.new_rows ? "good" : "idle", id: "new-rows" },
              { label: t.importUpdated, value: v.updated_rows, tone: v.updated_rows ? "warn" : "idle", id: "updated-rows" },
              { label: t.importUnchanged, value: v.unchanged_rows, tone: "idle", id: undefined },
            ]
          : [{ label: t.importValid, value: v.valid_rows, tone: "good", id: "valid-rows" }]),
        { label: t.importInvalid, value: v.invalid_rows, tone: v.invalid_rows ? "bad" : "good", id: "invalid-rows" },
        { label: t.importWarnings, value: v.warning_count, tone: v.warning_count ? "warn" : "good", id: undefined },
      ]
    : [];

  return (
    <div className="stack">
      {workspace && <Steps labels={t.importSteps} current={step} label={t.importStepsLabel} />}

      {error && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {error}
        </p>
      )}

      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && !batch && (
        <form className="card upload import-upload" onSubmit={onUpload}>
          <label className="field upload-zone">
            <span>{t.importFileLabel}</span>
            <input type="file" accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <div className="upload-side import-side">
            <fieldset className="field kind-choice">
              <legend>{t.importKindLabel}</legend>
              {(["suppliers", "products"] as const).map((k) => (
                <label key={k} className={`kind-option${kind === k ? " chosen" : ""}`}>
                  <input type="radio" name="kind" value={k} checked={kind === k} onChange={() => setKind(k)} />
                  <span>
                    <strong>{t.importKinds[k]}</strong>
                    <span className="muted">{t.importKindHints[k]}</span>
                  </span>
                </label>
              ))}
            </fieldset>
            <button type="submit" disabled={!file || busy !== null}>
              {busy === "upload" ? t.importUploading : t.importUpload}
            </button>
          </div>
          <div className="upload-hint">
            <p className="note compact">{t.importRoundTripHint}</p>
            <p className="note compact">{t.importDemoHint}</p>
          </div>
        </form>
      )}

      {batch && !result && (
        <Card title={t.importStepMapping}>
          <p className="file-chip">{t.importFileSummary(batch.file_name, batch.sheet_name, batch.row_count)}</p>
          <p className={`compact ${missingRequired ? "warn-text" : "ok-text"}`}>
            {missingRequired ? t.importMissingRequired(missingRequired) : t.importAllMapped}
          </p>
          <div className="scroll">
            <table className="grid mapping">
              <thead>
                <tr>
                  <th>{t.importField}</th>
                  <th>{t.importColumn}</th>
                </tr>
              </thead>
              <tbody>
                {batch.fields.map((f) => (
                  <tr key={f.name} className={f.required && !mapping[f.name] ? "row-missing" : undefined}>
                    <td>
                      {t.importFieldLabels[f.name] ?? f.label}
                      {f.required && <span className="required"> ({t.importRequired})</span>}
                    </td>
                    <td>
                      <select
                        aria-label={t.importFieldLabels[f.name] ?? f.label}
                        value={mapping[f.name] ?? ""}
                        onChange={(e) => changeMapping(f.name, e.target.value)}
                      >
                        <option value="">{t.importNotMapped}</option>
                        {batch.columns.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <details className="preview">
            <summary>{t.importPreview}</summary>
            <div className="scroll">
              <table className="grid small">
                <thead>
                  <tr>
                    <th>{t.importRow}</th>
                    {batch.columns.map((c) => (
                      <th key={c}>{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {batch.preview.map((r) => (
                    <tr key={r.row}>
                      <td>{r.row}</td>
                      {batch.columns.map((c) => (
                        <td key={c}>{r.values[c] ?? ""}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>

          <div className="actions">
            <button
              type="button"
              className={v ? "secondary" : undefined}
              onClick={onValidate}
              disabled={busy !== null}
            >
              {busy === "validate" ? t.importValidating : t.importValidate}
            </button>
            <button type="button" className="secondary" onClick={reset} disabled={busy !== null}>
              {t.importAnother}
            </button>
          </div>
        </Card>
      )}

      {v && batch && !result && (
        <Card title={t.importStepResults}>
          <section className={`stats${resultStats.length === 5 ? " stats-5" : ""}`} aria-label={t.importStepResults}>
            {resultStats.map((st) => (
              <div key={st.label} className={`stat stat-${st.tone}`}>
                <div className="stat-value" data-testid={st.id}>{st.value}</div>
                <div className="stat-label">{st.label}</div>
              </div>
            ))}
          </section>
          {v.not_in_file.length > 0 && <p className="note">{t.importNotInFile(v.not_in_file)}</p>}
          {v.changes.length > 0 && (
            <>
              <h3>{t.importChangesTitle}</h3>
              <p className="note compact">{t.importChangesIntro}</p>
              <div className="scroll">
                <table className="grid small" data-testid="changes">
                  <thead>
                    <tr>
                      <th>{t.importRow}</th>
                      <th>{t.importCode}</th>
                      <th>{t.importColumn}</th>
                      <th>{t.importBefore}</th>
                      <th>{t.importAfter}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {v.changes.map((c) => (
                      <tr key={`${c.row}-${c.field}`}>
                        <td>{c.row}</td>
                        <td>{c.code}</td>
                        <td>{c.column}</td>
                        <td>{shown(c.before, t.importEmpty)}</td>
                        <td>
                          <strong>{shown(c.after, t.importEmpty)}</strong>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          <h3>{t.importIssuesTitle}</h3>
          {v.issues.length === 0 ? (
            <p className="ok-text">{t.importNoIssues}</p>
          ) : (
            <div className="scroll">
              <table className="grid small" data-testid="issues">
                <thead>
                  <tr>
                    <th>{t.importRow}</th>
                    <th>{t.importColumn}</th>
                    <th>{t.importSeverity}</th>
                    <th>{t.importMessage}</th>
                    <th>{t.importValue}</th>
                  </tr>
                </thead>
                <tbody>
                  {v.issues.map((i, n) => (
                    <tr key={n}>
                      <td>
                        {i.sheet} · {i.row}
                      </td>
                      <td>{i.column ?? i.field}</td>
                      <td>
                        <span className={`pill ${i.severity === "error" ? "pill-high" : "pill-medium"}`}>
                          {t.importSeverityLabels[i.severity]}
                        </span>
                      </td>
                      <td>{i.message}</td>
                      <td>{i.value == null ? "" : String(i.value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="actions">
            <button type="button" onClick={onCommit} disabled={busy !== null || toSave(batch) === 0}>
              {busy === "commit" ? t.importCommitting : t.importCommit(v.new_rows ?? v.valid_rows, v.updated_rows)}
            </button>
          </div>
        </Card>
      )}

      {result && (
        <section className="card import-done" role="status">
          <h2>{t.importDoneTitle}</h2>
          <p data-testid="import-done">
            {t.importDone(result.created, result.updated, result.unchanged, result.skipped)}
          </p>
          <p className="muted">{t.importDoneNext}</p>
          <div className="actions">
            <Link href="/documents" className="button-link">
              {t.importGoDocuments}
            </Link>
            <button type="button" className="secondary" onClick={reset}>
              {t.importAnother}
            </button>
          </div>
        </section>
      )}

      {batch?.can_download_corrected && v && (
        <Card title={t.importCorrectedTitle}>
          <p className="note">{t.importCorrectedText}</p>
          <div className="actions">
            <button type="button" className="secondary" onClick={onDownload} disabled={busy !== null}>
              {busy === "download" ? t.importCorrectedBusy : t.importCorrectedButton}
            </button>
          </div>
        </Card>
      )}
    </div>
  );
}
