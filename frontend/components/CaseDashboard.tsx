"use client";

// Case dashboard: the five dimensions, then the flags.
// Each flag opens to show the rule (id + version), why it fired, the values it used,
// every piece of evidence (linked to the document page, field highlighted) and the
// reviewer's decision buttons. All wording comes from lib/copy.ts; flag explanations
// are filled-in templates stored by the backend, never AI text.

import Link from "next/link";
import { useState } from "react";
import type { Dimension, Flag, FlagDecision, FlagEvidence, UnconfirmedReading } from "@/lib/api";
import type { Copy } from "@/lib/copy";
import { useT } from "@/lib/i18n";

const STATUS_PILL: Record<Dimension["status"], string> = {
  good: "pill-good",
  warn: "pill-warn",
  bad: "pill-bad",
  unknown: "pill-idle",
};
const SEVERITY_PILL: Record<Flag["severity"], string> = {
  high: "pill-bad",
  medium: "pill-warn",
  low: "pill-idle",
  info: "pill-info",
};

const list = (t: Copy, items: string[]) => (items.length ? items.join(", ") : t.dimNothing);

/** The lines that explain one dimension, built from its structured inputs. */
function dimensionLines(t: Copy, d: Dimension): string[] {
  const i = d.inputs as Record<string, never>;
  switch (d.key) {
    case "evidence_completeness": {
      const label = (keys: string[]) => list(t, keys.map((k) => t.evidenceTypes[k] ?? k));
      return [t.dimPresent(label(i.present)), t.dimMissing(label(i.missing))];
    }
    case "data_consistency":
      return [t.dimConsistency(i.open_flags, (i.rules as string[]).join(", "))];
    case "supplier_identity":
      return [t.identityLevels[i.level] ?? i.level];
    case "document_freshness": {
      const docs = i.documents as { file_name: string; state: string; date: string | null }[];
      if (!docs.length) return [t.dimNoOriginDocs];
      return docs.map((doc) => t.dimFreshDoc(doc.file_name, t.freshnessStates[doc.state] ?? doc.state, doc.date));
    }
    case "origin_conflict": {
      const declared = i.declared as { value: string; preferential?: boolean; sources: string[] }[];
      const lines = declared.length
        ? declared.map((x) =>
            x.preferential
              ? t.dimDeclaredPreferential(x.value, x.sources.length)
              : t.dimDeclared(x.value, x.sources.length),
          )
        : [t.dimNoDeclared];
      if (i.recorded) lines.push(t.dimRecorded(i.recorded));
      return lines;
    }
  }
}

function DimensionCard({ d }: { d: Dimension }) {
  const t = useT();
  return (
    <div className="dimension" data-testid={`dimension-${d.key}`}>
      <div className="dimension-head">
        <strong>{t.dimensionLabels[d.key]}</strong>
        <span className={`pill ${STATUS_PILL[d.status]}`}>{t.dimensionStatus[d.status]}</span>
      </div>
      {dimensionLines(t, d).map((line, n) => (
        <div key={n} className="small">
          {line}
        </div>
      ))}
      <div className="muted dimension-limit">{t.dimensionLimits[d.key]}</div>
    </div>
  );
}

function valueText(v: unknown): string {
  return Array.isArray(v) ? v.join(", ") || "—" : String(v ?? "—");
}

function inputsText(inputs: Record<string, unknown>): string {
  return Object.entries(inputs)
    .map(([k, v]) => `${k.replaceAll("_", " ")}: ${valueText(v)}`)
    .join("; ");
}

function EvidenceLine({ ev }: { ev: FlagEvidence }) {
  const t = useT();
  const href = ev.document_id
    ? `/documents/${ev.document_id}${ev.extraction_id ? `?field=${ev.extraction_id}` : ""}`
    : null;
  return (
    <li>
      <span className="evidence-label">{ev.label}</span> — {ev.note}
      {ev.excerpt && <div className="muted">“{ev.excerpt}”</div>}
      {href && (
        <>
          {" "}
          <Link href={href}>{t.flagOpenSource}</Link>
        </>
      )}
    </li>
  );
}

/** D-050: the flag rests on readings nobody has confirmed; name them and link to each. */
function UnconfirmedBox({ readings }: { readings: UnconfirmedReading[] }) {
  const t = useT();
  return (
    <div className="unconfirmed" role="note" data-testid="unconfirmed-readings">
      <strong>{t.flagUnconfirmedTitle}</strong>
      <ul className="plain-list">
        {readings.map((r) => (
          <li key={r.extraction_id}>
            {t.flagUnconfirmedItem(
              r.raw_value,
              r.field_label,
              r.read_as ?? t.flagUnconfirmedNotUnderstood,
              r.confidence,
              r.label,
            )}{" "}
            <Link href={`/documents/${r.document_id}?field=${r.extraction_id}`}>{t.flagUnconfirmedCheck}</Link>
          </li>
        ))}
      </ul>
      <div className="small">{t.flagUnconfirmedIntro}</div>
    </div>
  );
}

function FlagCard({
  flag,
  busy,
  onDecide,
}: {
  flag: Flag;
  busy: boolean;
  onDecide: (flag: Flag, decision: FlagDecision, note: string) => void;
}) {
  const t = useT();
  const [note, setNote] = useState("");
  return (
    <details id={`flag-${flag.id}`} className={`flag flag-${flag.severity}`} data-testid="flag" data-rule={flag.rule_id}>
      <summary>
        <span className={`pill ${SEVERITY_PILL[flag.severity]}`}>{t.severities[flag.severity]}</span>{" "}
        <span className="muted">{flag.rule_id}</span> {flag.title}
        <span className="pill pill-idle spaced">{t.flagReviewStatuses[flag.review_status]}</span>
        {flag.status === "open" && flag.unconfirmed_readings.length > 0 && (
          <span className="pill pill-warn spaced">{t.flagUnconfirmedTag}</span>
        )}
      </summary>
      <div className="flag-body">
        <p className="muted compact">{t.flagRule(flag.rule_id, flag.rule_version, flag.rule_name)}</p>
        {flag.status === "resolved" && (
          <p className="compact" data-testid="resolved-reason">
            <strong>{t.flagResolvedWhy}:</strong> {t.flagResolvedReasons[flag.resolved_reason ?? "unknown"]}
          </p>
        )}
        {flag.status === "open" && flag.unconfirmed_readings.length > 0 && (
          <UnconfirmedBox readings={flag.unconfirmed_readings} />
        )}
        <p className="compact">
          <strong>{t.flagWhenFires}:</strong> {flag.rule_description}
        </p>
        <p className="compact">
          <strong>{t.flagWhy}:</strong> {flag.explanation}
        </p>
        {Object.keys(flag.inputs).length > 0 && (
          <>
            <h3>{t.flagInputs}</h3>
            <dl className="inputs">
              {Object.entries(flag.inputs).map(([k, v]) => (
                <div key={k}>
                  <dt>{k.replaceAll("_", " ")}</dt>
                  <dd>{valueText(v)}</dd>
                </div>
              ))}
            </dl>
          </>
        )}
        <h3>{t.flagEvidence}</h3>
        <ul className="plain-list">
          {flag.evidence.map((ev, n) => (
            <EvidenceLine key={n} ev={ev} />
          ))}
        </ul>
        <p className="compact">
          <strong>{t.flagAction}:</strong> {flag.suggested_action}
        </p>
        {flag.status === "open" && (
          <>
            <h3>{t.flagDecisionTitle}</h3>
            <div className="inline-form">
              <label className="sr-only" htmlFor={`note-${flag.id}`}>
                {t.flagNoteLabel}
              </label>
              <input
                id={`note-${flag.id}`}
                placeholder={t.flagNoteLabel}
                value={note}
                maxLength={2000}
                onChange={(e) => setNote(e.target.value)}
              />
              <button type="button" disabled={busy} onClick={() => onDecide(flag, "accept", note)}>
                {t.flagAccept}
              </button>
              <button type="button" className="secondary" disabled={busy} onClick={() => onDecide(flag, "needs_info", note)}>
                {t.flagNeedsInfo}
              </button>
              <button
                type="button"
                className="secondary"
                disabled={busy || !note.trim()}
                onClick={() => onDecide(flag, "dismiss", note)}
              >
                {t.flagDismiss}
              </button>
            </div>
          </>
        )}
        {flag.decisions.length > 0 && (
          <>
            <h3>{t.flagHistory}</h3>
            <ul className="plain-list small">
              {flag.decisions.map((d, n) =>
                d.decision === "reopened" ? (
                  <li key={n}>
                    <strong>{t.flagReopenedLine(new Date(d.decided_at).toLocaleString())}</strong>
                    {d.inputs_then && (
                      <div className="muted">
                        {t.flagValuesThen}: {inputsText(d.inputs_then)}
                      </div>
                    )}
                  </li>
                ) : (
                  <li key={n}>
                    {t.flagDecisionLine(
                      t.flagDecisionWords[d.decision] ?? d.decision,
                      d.decided_by,
                      new Date(d.decided_at).toLocaleString(),
                      d.note,
                    )}
                  </li>
                ),
              )}
            </ul>
          </>
        )}
      </div>
    </details>
  );
}

export default function CaseDashboard({
  dimensions,
  flags,
  analyzed,
  busy,
  onDecide,
}: {
  dimensions: Dimension[];
  flags: Flag[];
  analyzed: boolean;
  busy: boolean;
  onDecide: (flag: Flag, decision: FlagDecision, note: string) => void;
}) {
  const t = useT();
  const open = flags.filter((f) => f.status === "open");
  const resolved = flags.filter((f) => f.status === "resolved");
  return (
    <>
      <section className="card" aria-labelledby="dashboard-heading">
        <h2 id="dashboard-heading">{t.dashboardTitle}</h2>
        <p className="note compact">{t.dashboardIntro}</p>
        <div className="dimensions">
          {dimensions.map((d) => (
            <DimensionCard key={d.key} d={d} />
          ))}
        </div>
      </section>

      <section className="card" aria-labelledby="flags-heading" data-testid="flags">
        <h2 id="flags-heading">{t.flagsTitle}</h2>
        <p className="note compact">{t.flagsIntro}</p>
        {!analyzed ? (
          <p>{t.flagsNotRun}</p>
        ) : open.length === 0 ? (
          <p>{t.flagsNone}</p>
        ) : (
          open.map((f) => <FlagCard key={f.id} flag={f} busy={busy} onDecide={onDecide} />)
        )}
        {resolved.length > 0 && (
          <details className="resolved">
            <summary className="muted">{t.flagsResolvedTitle(resolved.length)}</summary>
            {resolved.map((f) => (
              <FlagCard key={f.id} flag={f} busy={busy} onDecide={onDecide} />
            ))}
          </details>
        )}
      </section>
    </>
  );
}
