"use client";

// The welcome block on the home page (Stage 8.5 step 4, D-053): what OriginIQ
// is, who it is for, and where to start. A person can hide it; the choice is
// kept in this browser (localStorage), like the language.

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { useT } from "@/lib/i18n";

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
 * `demoCaseId` comes from the overview (the backend knows which case is the demo
 * showcase). Without it the button opens the case list instead. `undefined`
 * means the overview is still loading: no hint yet, so "not loaded" never flashes.
 */
export default function Welcome({ demoCaseId }: { demoCaseId: string | null | undefined }) {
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
        <ul className="welcome-points">
          {t.welcomePoints.map((p) => (
            <li key={p.title}>
              <strong>{p.title}</strong> {p.body}
            </li>
          ))}
        </ul>
        <p className="muted">{t.welcomeFor}</p>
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
