"use client";

// The welcome block on the home page (Stage 8.5 step 4, D-053): what OriginIQ
// is, who it is for, and where to start. A person can hide it; the choice is
// kept in this browser (localStorage), like the language.
// Once the demo case is analysed it shows one real conflict from it (the backend
// picks it: services/overview.py, demo_snapshot) instead of describing one.

import Link from "next/link";
import { useSyncExternalStore } from "react";
import type { DemoSnapshot } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { Badge, SEVERITY_TONE } from "@/components/ui";

const STORAGE_KEY = "originiq:welcome-hidden";
const listeners = new Set<() => void>();

function readHidden(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "1";
  } catch {
    return false; // storage blocked: always show the welcome
  }
}

function subscribe(onChange: () => void): () => void {
  listeners.add(onChange);
  return () => listeners.delete(onChange);
}

export function setWelcomeHidden(hidden: boolean) {
  try {
    if (hidden) window.localStorage.setItem(STORAGE_KEY, "1");
    else window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // storage blocked: the choice lasts until the page reloads
  }
  listeners.forEach((fn) => fn());
}

/** true / false in the browser; null on the server, where we cannot know yet. */
export function useWelcomeHidden(): boolean | null {
  return useSyncExternalStore(subscribe, readHidden, () => null);
}

/**
 * One question, each source's answer side by side, and the flag it raised.
 * Between two cards, "=" or "≠" says whether the answer changed; the cards
 * themselves never say which source is right (only a person decides).
 */
function Snapshot({ snap }: { snap: DemoSnapshot }) {
  const t = useT();
  return (
    <figure className="snapshot" data-testid="demo-snapshot">
      <figcaption className="snapshot-head">
        <span className="muted">{t.snapshotCaption}</span>
        <span className="snapshot-question">
          <strong>{t.claimLabels[snap.question]}</strong>
          <Badge tone="high">{t.snapshotDisagree}</Badge>
        </span>
      </figcaption>
      <ol className="snapshot-sources">
        {snap.sources.map((s, i) => {
          const prev = snap.sources[i - 1];
          const label = s.doc_type ? (t.docTypes as Record<string, string>)[s.doc_type] ?? s.doc_type : t.whoYourRecords;
          return (
            <li key={i} className="snapshot-item">
              {prev && (
                <span
                  className={prev.value === s.value ? "snapshot-sep" : "snapshot-sep differs"}
                  role="img"
                  aria-label={prev.value === s.value ? t.snapshotSame : t.snapshotDiffers}
                >
                  {prev.value === s.value ? "=" : "≠"}
                </span>
              )}
              <div className="snapshot-card" title={s.file_name ?? undefined}>
                <span className="snapshot-source">{label}</span>
                <span className="snapshot-value">{s.value}</span>
                {s.value_as_printed && s.value_as_printed !== s.value && (
                  <span className="muted snapshot-printed">“{s.value_as_printed}”</span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
      {snap.flag && (
        <p className="snapshot-flag">
          <span className="muted">{t.snapshotFlag}:</span>{" "}
          <Badge tone={SEVERITY_TONE[snap.flag.severity]}>{t.severities[snap.flag.severity]}</Badge>{" "}
          <span>{snap.flag.rule_id} · {snap.flag.title}</span>{" "}
          <Link href={`/cases/${snap.case_id}#flag-${snap.flag.id}`}>{t.snapshotOpenFlag} →</Link>
        </p>
      )}
    </figure>
  );
}

/**
 * `demoCaseId` comes from the overview (the backend knows which case is the demo
 * showcase). Without it the button opens the case list instead. `undefined`
 * means the overview is still loading: no hint yet, so "not loaded" never flashes.
 */
export default function Welcome({
  demoCaseId,
  snapshot,
}: {
  demoCaseId: string | null | undefined;
  snapshot?: DemoSnapshot | null;
}) {
  const t = useT();
  const hidden = useWelcomeHidden();
  // Render nothing until the browser has said whether it was hidden, so a
  // returning person does not see the block flash on every visit.
  if (hidden !== false) return null;

  return (
    <section className="welcome card" aria-labelledby="welcome-title">
      <div className="welcome-text">
        <h2 id="welcome-title">{t.welcomeTitle}</h2>
        <p className="welcome-lead">{t.welcomeLead}</p>
        {snapshot ? (
          <>
            <Snapshot snap={snapshot} />
            {/* The three points shrink to one line: the example shows them. */}
            <p className="welcome-steps">
              {t.welcomePoints.map((p, i) => (
                <span key={p.title}>
                  {i > 0 && <span aria-hidden="true"> → </span>}
                  {p.title.replace(/\.$/, "")}
                </span>
              ))}
            </p>
          </>
        ) : (
          <ul className="welcome-points">
            {t.welcomePoints.map((p) => (
              <li key={p.title}>
                <strong>{p.title}</strong> {p.body}
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="welcome-actions">
        <Link href={demoCaseId ? `/cases/${demoCaseId}` : "/cases"} className="button-link">
          {t.welcomeOpenDemo}
        </Link>
        {demoCaseId !== undefined && (
          <span className="muted">{demoCaseId ? t.welcomeOpenDemoHint : t.welcomeNoDemoHint}</span>
        )}
        <Link href="/guide" className="button-link secondary">{t.welcomeGuide}</Link>
        <button type="button" className="linklike welcome-hide" onClick={() => setWelcomeHidden(true)}>
          {t.welcomeHide}
        </button>
      </div>
    </section>
  );
}
