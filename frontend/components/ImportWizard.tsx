"use client";

// Three-step import: upload -> check mapping + validate -> save valid rows.
// All checks happen in the backend; this screen only shows what the API returns.
// Excel round trip (D-044): uploading the same file again shows what changes before
// saving, and "Download corrected file" gives the person's own file back, marked up.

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

  return (
    <div className="stack">
      {error && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {error}
        </p>
      )}

      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && !batch && (
        <form className="card" onSubmit={onUpload}>
          <fieldset className="field">
            <legend>{t.importKindLabel}</legend>
            {(["suppliers", "products"] as const).map((k) => (
              <label key={k} className="radio">
                <input
                  type="radio"
                  name="kind"
                  value={k}
                  checked={kind === k}
                  onChange={() => setKind(k)}
                />
                {t.importKinds[k]}
              </label>
            ))}
          </fieldset>
          <label className="field">
            <span>{t.importFileLabel}</span>
            <input
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <button type="submit" disabled={!file || busy !== null}>
            {busy === "upload" ? t.importUploading : t.importUpload}
          </button>
          <p className="note">{t.importRoundTripHint}</p>
          <p className="note">{t.importDemoHint}</p>
        </form>
      )}

      {batch && !result && (
        <section className="card" aria-labelledby="mapping-heading">
          <h2 id="mapping-heading">{t.importStepMapping}</h2>
          <p className="note">{t.importFileSummary(batch.file_name, batch.sheet_name, batch.row_count)}</p>
          <table className="grid">
            <thead>
              <tr>
                <th>{t.importField}</th>
                <th>{t.importColumn}</th>
              </tr>
            </thead>
            <tbody>
              {batch.fields.map((f) => (
                <tr key={f.name}>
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

          <h3>{t.importPreview}</h3>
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

          <div className="actions">
            <button type="button" onClick={onValidate} disabled={busy !== null}>
              {busy === "validate" ? t.importValidating : t.importValidate}
            </button>
            <button type="button" className="secondary" onClick={reset} disabled={busy !== null}>
              {t.importAnother}
            </button>
          </div>
        </section>
      )}

      {batch?.validation && !result && (
        <section className="card" aria-labelledby="results-heading">
          <h2 id="results-heading">{t.importStepResults}</h2>
          <dl className="status">
            <dt>{t.importValid}</dt>
            <dd data-testid="valid-rows">{batch.validation.valid_rows}</dd>
            <dt>{t.importInvalid}</dt>
            <dd data-testid="invalid-rows">{batch.validation.invalid_rows}</dd>
            <dt>{t.importWarnings}</dt>
            <dd>{batch.validation.warning_count}</dd>
            {batch.validation.new_rows !== null && (
              <>
                <dt>{t.importNew}</dt>
                <dd data-testid="new-rows">{batch.validation.new_rows}</dd>
                <dt>{t.importUpdated}</dt>
                <dd data-testid="updated-rows">{batch.validation.updated_rows}</dd>
                <dt>{t.importUnchanged}</dt>
                <dd>{batch.validation.unchanged_rows}</dd>
              </>
            )}
          </dl>
          {batch.validation.not_in_file.length > 0 && (
            <p className="note">{t.importNotInFile(batch.validation.not_in_file)}</p>
          )}
          {batch.validation.changes.length > 0 && (
            <>
              <h3>{t.importChangesTitle}</h3>
              <p className="note">{t.importChangesIntro}</p>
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
                    {batch.validation.changes.map((c) => (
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
          {batch.validation.issues.length === 0 ? (
            <p>{t.importNoIssues}</p>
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
                  {batch.validation.issues.map((i, n) => (
                    <tr key={n}>
                      <td>
                        {i.sheet} · {i.row}
                      </td>
                      <td>{i.column ?? i.field}</td>
                      <td>
                        <span className={`pill ${i.severity === "error" ? "pill-bad" : "pill-warn"}`}>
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
            <button
              type="button"
              onClick={onCommit}
              disabled={busy !== null || toSave(batch) === 0}
            >
              {busy === "commit"
                ? t.importCommitting
                : t.importCommit(
                    batch.validation.new_rows ?? batch.validation.valid_rows,
                    batch.validation.updated_rows,
                  )}
            </button>
          </div>
        </section>
      )}

      {result && (
        <section className="card" role="status">
          <p data-testid="import-done">
            {t.importDone(result.created, result.updated, result.unchanged, result.skipped)}
          </p>
          <button type="button" onClick={reset}>
            {t.importAnother}
          </button>
        </section>
      )}

      {batch?.can_download_corrected && batch.validation && (
        <section className="card" aria-labelledby="corrected-heading">
          <h2 id="corrected-heading">{t.importCorrectedTitle}</h2>
          <p className="note">{t.importCorrectedText}</p>
          <div className="actions">
            <button type="button" className="secondary" onClick={onDownload} disabled={busy !== null}>
              {busy === "download" ? t.importCorrectedBusy : t.importCorrectedButton}
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
