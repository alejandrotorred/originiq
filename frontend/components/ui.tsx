// Shared building blocks of the design system (Stage 8.5 step 3, D-053).
// They only add the right class names; the look lives in app/globals.css.
// New screens use these instead of writing their own markup and classes.
// No text is written here: callers pass strings from lib/copy.ts.

import Link from "next/link";
import type { ReactNode } from "react";

/** The five label tones from D-053. A badge always shows a word, never colour alone. */
export type Tone = "high" | "medium" | "low" | "info" | "ok";

/** Maps a flag severity from the API to a tone (the two lists use the same words). */
export const SEVERITY_TONE: Record<string, Tone> = {
  high: "high",
  medium: "medium",
  low: "low",
  info: "info",
};

/** A small status label, e.g. "High" in red or "Confirmed" in green. */
export function Badge({ tone, children, className }: { tone: Tone; children: ReactNode; className?: string }) {
  return <span className={`pill pill-${tone}${className ? ` ${className}` : ""}`}>{children}</span>;
}

/** A white box with a border. `title` becomes its heading. */
export function Card({
  title,
  children,
  className,
  id,
}: {
  title?: ReactNode;
  children: ReactNode;
  className?: string;
  id?: string;
}) {
  return (
    <section id={id} className={`card${className ? ` ${className}` : ""}`}>
      {title && <h2>{title}</h2>}
      {children}
    </section>
  );
}

/** Top of a page: the title, one line saying what the page is for, and its main buttons. */
export function PageHeader({ title, lead, actions }: { title: ReactNode; lead?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {lead && <p className="tagline">{lead}</p>}
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}

/** Shown when a list is empty: what is missing and the next thing to do. */
export function EmptyState({ title, children, action }: { title: ReactNode; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      {children && <p>{children}</p>}
      {action && <p>{action}</p>}
    </div>
  );
}

/**
 * Where this page sits: "Cases / Case 2". The last item is the current page
 * (not a link, marked aria-current). Leave `current` out while it is loading.
 */
export function Breadcrumbs({
  label,
  items,
  current,
}: {
  label: string;
  items: { href: string; label: ReactNode }[];
  current?: ReactNode;
}) {
  return (
    <nav className="breadcrumbs" aria-label={label}>
      <ol>
        {items.map((item) => (
          <li key={item.href}>
            <Link href={item.href}>{item.label}</Link>
          </li>
        ))}
        {current && <li aria-current="page">{current}</li>}
      </ol>
    </nav>
  );
}
