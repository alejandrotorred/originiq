"use client";

// Case header and side-column parts for D-054 and D-055:
//  - PeriodLine: the period under the case title, with an inline editor that can
//    take the invoice dates the backend suggests (never applied by itself),
//  - ArchivedNotice: shown on an archived case, with Restore,
//  - ManageCard: Archive, and Delete only while nobody has decided anything
//    (the backend checks it again; the person types the title to confirm).

import { useState } from "react";
import type { CaseDetail } from "@/lib/api";
import { useLocale, useT } from "@/lib/i18n";
import { formatDay, periodLabel } from "@/lib/period";

type Run = (key: string, action: () => Promise<void>) => Promise<boolean>;

export function PeriodLine({
  detail,
  busy,
  run,
  onSave,
}: {
  detail: CaseDetail;
  busy: string | null;
  run: Run;
  /** Sends the period (both null clears it) and returns the success message. */
  onSave: (start: string | null, end: string | null) => Promise<void>;
}) {
  const t = useT();
  const locale = useLocale();
  const [editing, setEditing] = useState(false);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [hint, setHint] = useState<string | null>(null);

  const label = periodLabel(detail.period_start, detail.period_end, t, locale);
  const suggested = periodLabel(detail.suggested_period_start, detail.suggested_period_end, t, locale);

  function open() {
    setStart(detail.period_start ?? "");
    setEnd(detail.period_end ?? "");
    setHint(null);
    setEditing(true);
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!start !== !end) {
      setHint(t.periodNeedsBoth);
      return;
    }
    const ok = await run("period", () => onSave(start || null, end || null));
    if (ok) setEditing(false);
  }

  async function clear() {
    const ok = await run("period", () => onSave(null, null));
    if (ok) setEditing(false);
  }

  if (!editing) {
    return (
      <p className="case-period compact" data-testid="case-period">
        <span className="muted">{t.periodLabel}:</span> {label ?? <span className="muted">{t.periodNone}</span>}{" "}
        <button type="button" className="linklike" disabled={busy !== null} onClick={open}>
          {label ? t.periodChange : t.periodSet}
        </button>
      </p>
    );
  }

  return (
    <form className="period-form" onSubmit={save} aria-label={t.periodLabel}>
      <p className="muted compact">{t.periodOptional}</p>
      <div className="form-row">
        <label className="field">
          <span>{t.periodStart}</span>
          <input type="date" value={start} onChange={(e) => setStart(e.target.value)} autoFocus />
        </label>
        <label className="field">
          <span>{t.periodEnd}</span>
          <input type="date" value={end} min={start || undefined} onChange={(e) => setEnd(e.target.value)} />
        </label>
      </div>
      {suggested && (
        <button
          type="button"
          className="linklike"
          onClick={() => {
            setStart(detail.suggested_period_start!);
            setEnd(detail.suggested_period_end!);
          }}
        >
          {t.periodUseInvoices(suggested)}
        </button>
      )}
      {hint && (
        <p className="note-inline" role="alert">
          {hint}
        </p>
      )}
      <div className="actions top">
        <button type="submit" disabled={busy !== null}>
          {t.periodSave}
        </button>
        {label && (
          <button type="button" className="secondary" disabled={busy !== null} onClick={clear}>
            {t.periodClear}
          </button>
        )}
        <button type="button" className="secondary" onClick={() => setEditing(false)}>
          {t.casesCancel}
        </button>
      </div>
    </form>
  );
}

export function ArchivedNotice({
  detail,
  busy,
  onRestore,
}: {
  detail: CaseDetail;
  busy: string | null;
  onRestore: () => void;
}) {
  const t = useT();
  const locale = useLocale();
  if (!detail.archived_at) return null;
  const when = formatDay(detail.archived_at.slice(0, 10), locale);
  return (
    <section className="archived-notice" data-testid="archived-notice">
      <p className="compact">{t.caseArchivedNotice(detail.archived_by ?? "—", when)}</p>
      <button type="button" className="secondary" disabled={busy !== null} onClick={onRestore}>
        {t.caseRestore}
      </button>
    </section>
  );
}

export function ManageCard({
  detail,
  busy,
  onArchive,
  onDelete,
}: {
  detail: CaseDetail;
  busy: string | null;
  onArchive: () => void;
  onDelete: (typedTitle: string) => void;
}) {
  const t = useT();
  const [confirming, setConfirming] = useState(false);
  const [typed, setTyped] = useState("");

  return (
    <section className="card" aria-labelledby="case-manage-heading" data-testid="case-manage">
      <h2 id="case-manage-heading">{t.caseManageTitle}</h2>
      {!detail.archived_at && (
        <>
          <p className="muted compact">{t.caseArchiveBody}</p>
          <button type="button" className="secondary" disabled={busy !== null} onClick={onArchive}>
            {t.caseArchive}
          </button>
        </>
      )}
      {detail.can_delete ? (
        <>
          <p className="muted compact manage-gap">{t.caseDeleteBody}</p>
          {!confirming ? (
            <button type="button" className="secondary danger" disabled={busy !== null} onClick={() => setConfirming(true)}>
              {t.caseDelete}
            </button>
          ) : (
            <form
              className="stack-sm"
              onSubmit={(e) => {
                e.preventDefault();
                onDelete(typed);
              }}
            >
              <label className="field">
                <span>{t.caseDeleteConfirmLabel(detail.title)}</span>
                <input value={typed} autoFocus onChange={(e) => setTyped(e.target.value)} />
              </label>
              <div className="actions top">
                <button type="submit" className="danger" disabled={typed.trim() !== detail.title || busy !== null}>
                  {busy === "delete" ? t.caseDeleting : t.caseDeleteConfirm}
                </button>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setConfirming(false);
                    setTyped("");
                  }}
                >
                  {t.caseDeleteCancel}
                </button>
              </div>
            </form>
          )}
        </>
      ) : (
        <p className="muted compact manage-gap">{t.caseDeleteBlocked}</p>
      )}
    </section>
  );
}
