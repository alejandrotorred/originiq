"use client";

// The case summary (Stage 6). The backend writes it from the case's evidence, with an
// AI model if one is configured (and only if its answer passes every check), otherwise
// with a fixed template. This panel shows each sentence with its citation ids, the
// evidence each id points at, and how the summary was made (AI or template, and why).

import Link from "next/link";
import { useEffect, useState } from "react";
import { generateNarrative, getNarrative, type NarrativeEvidence, type NarrativeState } from "@/lib/api";
import { useLocale, useT } from "@/lib/i18n";
import { errorText } from "@/lib/useWorkspace";

function evidenceHref(ev: NarrativeEvidence): string | null {
  if (ev.document_id) {
    return `/documents/${ev.document_id}${ev.extraction_id ? `?field=${ev.extraction_id}` : ""}`;
  }
  if (ev.flag_id) return `#flag-${ev.flag_id}`;
  return null;
}

export default function NarrativePanel({
  workspaceId,
  caseId,
  analyzed,
  analyzedAt,
}: {
  workspaceId: string;
  caseId: string;
  analyzed: boolean;
  analyzedAt: string | null;
}) {
  const t = useT();
  const [state, setState] = useState<NarrativeState | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Reload when the language changes: a template summary can be shown in Spanish (D-041).
  const locale = useLocale();
  useEffect(() => {
    let alive = true;
    getNarrative(workspaceId, caseId)
      .then((s) => alive && setState(s))
      .catch((err) => alive && setError(errorText(err)));
    return () => {
      alive = false;
    };
  }, [workspaceId, caseId, locale]);

  const onGenerate = async () => {
    setBusy(true);
    setError(null);
    try {
      setState(await generateNarrative(workspaceId, caseId));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  const n = state?.narrative ?? null;
  const byId = new Map((n?.evidence ?? []).map((e) => [e.id, e]));
  // A summary written before the latest analysis may be out of date.
  const stale = n && analyzedAt && new Date(n.created_at) < new Date(analyzedAt);

  return (
    <section className="card" aria-labelledby="narrative-heading" data-testid="narrative">
      <h2 id="narrative-heading">{t.narrativeTitle}</h2>
      <p className="note compact">{t.narrativeIntro}</p>

      <div className="actions top">
        <button type="button" onClick={onGenerate} disabled={busy || !analyzed}>
          {busy ? t.narrativeGenerating : n ? t.narrativeRegenerate : t.narrativeGenerate}
        </button>
        {state && (
          <span className="note compact">{t.narrativeWillUse(state.llm_provider, state.llm_available)}</span>
        )}
      </div>
      {!analyzed && <p className="muted">{t.narrativeNotAnalyzed}</p>}
      {error && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {error}
        </p>
      )}

      {analyzed && !n && state && <p className="muted">{t.narrativeNone}</p>}

      {n && (
        <div className="narrative" data-method={n.method}>
          <p>
            <span className={`pill ${n.method === "llm" ? "pill-warn" : "pill-good"}`}>
              {n.method === "llm" ? t.narrativeByLlm(n.provider, n.model) : t.narrativeByTemplate}
            </span>
            {stale && <span className="muted"> · {t.narrativeStale}</span>}
          </p>

          <ul className="plain-list narrative-statements">
            {n.statements.map((s, i) => (
              <li key={i}>
                {s.text}{" "}
                {s.citations.map((c) => (
                  <a key={c} href={`#cite-${n.id}-${c}`} className="citation">
                    [{c}]
                  </a>
                ))}
              </li>
            ))}
          </ul>

          {n.insufficient_evidence.length > 0 && (
            <>
              <h3>{t.narrativeGaps}</h3>
              <ul className="plain-list">
                {n.insufficient_evidence.map((g, i) => (
                  <li key={i}>{g}</li>
                ))}
              </ul>
            </>
          )}

          <p className="note">{n.caveat}</p>

          {n.fallback_reason && (
            <details>
              <summary>{t.narrativeFallback}</summary>
              <p className="muted">{n.fallback_reason}</p>
            </details>
          )}

          <details>
            <summary>{t.narrativeEvidenceTitle}</summary>
            <ul className="plain-list">
              {n.statements
                .flatMap((s) => s.citations)
                .filter((c, i, all) => all.indexOf(c) === i)
                .map((c) => {
                  const ev = byId.get(c);
                  if (!ev) return null;
                  const href = evidenceHref(ev);
                  return (
                    <li key={c} id={`cite-${n.id}-${c}`}>
                      <strong>{c}</strong> — {ev.text}{" "}
                      {href &&
                        (href.startsWith("#") ? (
                          <a href={href}>{t.narrativeGoToFlag}</a>
                        ) : (
                          <Link href={href}>{t.narrativeOpen}</Link>
                        ))}
                    </li>
                  );
                })}
            </ul>
          </details>

          <p className="muted">
            {t.narrativeMeta(new Date(n.created_at).toLocaleString(), n.created_by, n.prompt_version, n.attempts)}
          </p>
        </div>
      )}
    </section>
  );
}
