"use client";

// The analyst's conclusion (D-047). The person picks the country, the kind of origin and the
// evidence it rests on; the backend only checks the record is complete and keeps it.
// Shown as a person's decision, never as a system result.

import Link from "next/link";
import { useState } from "react";
import { recordConclusion, type CaseDetail, type Conclusion, type OriginKind } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { errorText } from "@/lib/useWorkspace";

function CurrentConclusion({ c }: { c: Conclusion }) {
  const t = useT();
  return (
    <div data-testid="conclusion">
      <p className="note compact">
        <strong>{t.conclusionByPerson(c.decided_by, new Date(c.decided_at).toLocaleString())}</strong>
      </p>
      <dl className="inputs">
        <div>
          <dt>{t.conclusionCountry}</dt>
          <dd>{c.country}</dd>
        </div>
        <div>
          <dt>{t.conclusionKind}</dt>
          <dd>
            {t.originKinds[c.origin_kind] ?? c.origin_kind}
            {c.framework ? ` · ${c.framework}` : ""}
          </dd>
        </div>
        {c.jurisdiction && (
          <div>
            <dt>{t.conclusionJurisdiction}</dt>
            <dd>{c.jurisdiction}</dd>
          </div>
        )}
        <div>
          <dt>{t.conclusionValidUntil}</dt>
          <dd>{c.valid_until ?? t.conclusionNoEnd}</dd>
        </div>
        {c.note && (
          <div>
            <dt>{t.conclusionNote}</dt>
            <dd>“{c.note}”</dd>
          </div>
        )}
      </dl>
      {c.expired && <p className="bad-text">{t.conclusionExpired}</p>}
      <h3>{t.conclusionEvidenceTitle}</h3>
      <ul className="plain-list small">
        {c.evidence.map((e, n) => (
          <li key={n}>
            {t.claimLabels[e.claim_type] ?? e.claim_type}: <strong>{e.value}</strong> · {e.label}
            {e.document_id && (
              <>
                {" "}
                <Link href={`/documents/${e.document_id}`}>{t.flagOpenSource}</Link>
              </>
            )}
            {!e.still_in_case && <span className="bad-text"> ({t.conclusionGone})</span>}
          </li>
        ))}
      </ul>
      {c.open_high_flags.length > 0 && (
        <p className="bad-text small">
          {t.conclusionOpenHigh(c.open_high_flags.map((f) => `${f.rule_id} (${f.title})`).join(", "))}
        </p>
      )}
    </div>
  );
}

export default function ConclusionPanel({
  workspaceId,
  detail,
  onSaved,
}: {
  workspaceId: string;
  detail: CaseDetail;
  onSaved: (detail: CaseDetail) => void;
}) {
  const t = useT();
  const current = detail.conclusions[0] ?? null;
  const earlier = detail.conclusions.slice(1);
  const [country, setCountry] = useState("");
  const [kind, setKind] = useState<OriginKind>("non_preferential");
  const [framework, setFramework] = useState("");
  const [validUntil, setValidUntil] = useState("");
  const [note, setNote] = useState("");
  const [chosen, setChosen] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const analyzed = detail.analyzed_at !== null;
  const highOpen = detail.flags.some((f) => f.status === "open" && f.severity === "high");
  const code = country.trim().toUpperCase();
  // Same checks as the backend, so the person sees why before sending. Only a 2-letter code
  // can be compared here; for a country name the backend gives the answer.
  // Evidence must be about the same kind of origin as the conclusion (D-048).
  const backed =
    code.length !== 2 ||
    detail.claims.some(
      (c) =>
        chosen.includes(c.id) &&
        c.value === code &&
        (c.origin_kind === "preferential") === (kind === "preferential"),
    );
  const noteNeeded = highOpen || !backed;
  const ready =
    country.trim().length >= 2 &&
    chosen.length > 0 &&
    (kind === "non_preferential" || framework.trim() !== "") &&
    (!noteNeeded || note.trim() !== "");

  const toggle = (id: string) =>
    setChosen((list) => (list.includes(id) ? list.filter((x) => x !== id) : [...list, id]));

  async function save() {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const updated = await recordConclusion(workspaceId, detail.id, {
        country: country.trim(),
        origin_kind: kind,
        framework: kind === "preferential" ? framework.trim() : undefined,
        claim_ids: chosen,
        valid_until: validUntil || undefined,
        note: note.trim() || undefined,
      });
      onSaved(updated);
      setSaved(true);
      setCountry("");
      setFramework("");
      setValidUntil("");
      setNote("");
      setChosen([]);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card" aria-labelledby="conclusion-heading" data-testid="conclusion-panel">
      <h2 id="conclusion-heading">{t.conclusionTitle}</h2>
      <p className="note compact">{t.conclusionIntro}</p>
      {current ? <CurrentConclusion c={current} /> : <p>{t.conclusionNone}</p>}
      {saved && (
        <p className="notice" role="status">
          {t.conclusionSaved}
        </p>
      )}

      {earlier.length > 0 && (
        <details>
          <summary className="muted">{t.conclusionEarlier(earlier.length)}</summary>
          <ul className="plain-list small">
            {earlier.map((c) => (
              <li key={c.id}>
                {t.conclusionEarlierLine(
                  c.country,
                  t.originKinds[c.origin_kind] ?? c.origin_kind,
                  c.decided_by,
                  new Date(c.decided_at).toLocaleString(),
                )}
                {c.note && <span className="muted"> — “{c.note}”</span>}
              </li>
            ))}
          </ul>
        </details>
      )}

      {!analyzed ? (
        <p className="muted">{t.conclusionNotRun}</p>
      ) : (
        <details open={!current}>
          <summary>{current ? t.conclusionRecordNew : t.conclusionRecord}</summary>
          <label className="field">
            <span>{t.conclusionCountry}</span>
            <input
              value={country}
              maxLength={60}
              placeholder={t.conclusionCountryHint}
              onChange={(e) => setCountry(e.target.value)}
            />
          </label>
          <label className="field">
            <span>{t.conclusionKind}</span>
            <select value={kind} onChange={(e) => setKind(e.target.value as OriginKind)}>
              <option value="non_preferential">{t.originKinds.non_preferential}</option>
              <option value="preferential">{t.originKinds.preferential}</option>
            </select>
          </label>
          {kind === "preferential" && (
            <label className="field">
              <span>{t.conclusionFramework}</span>
              <input
                value={framework}
                maxLength={200}
                placeholder={t.conclusionFrameworkHint}
                onChange={(e) => setFramework(e.target.value)}
              />
            </label>
          )}
          <fieldset className="field">
            <legend>{t.conclusionEvidence}</legend>
            {detail.claims.map((c) => (
              <label key={c.id} className="small">
                <input type="checkbox" checked={chosen.includes(c.id)} onChange={() => toggle(c.id)} />{" "}
                {t.claimLabels[c.claim_type] ?? c.claim_type}: <strong>{c.value}</strong> · {c.source.label}
              </label>
            ))}
          </fieldset>
          <label className="field">
            <span>{t.conclusionValidUntil}</span>
            <input type="date" value={validUntil} onChange={(e) => setValidUntil(e.target.value)} />
          </label>
          <label className="field">
            <span>{t.conclusionNote}</span>
            <textarea value={note} maxLength={2000} rows={3} onChange={(e) => setNote(e.target.value)} />
          </label>
          {highOpen && <p className="note compact">{t.conclusionNoteNeededHigh}</p>}
          {!backed && <p className="note compact">{t.conclusionNoteNeededCountry(code)}</p>}
          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
          <button type="button" onClick={save} disabled={busy || !ready}>
            {busy ? t.conclusionSaving : t.conclusionRecord}
          </button>
        </details>
      )}
    </section>
  );
}
