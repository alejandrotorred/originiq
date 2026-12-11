// Case periods (D-054). The backend stores two real dates; the screen writes the
// label: a whole calendar year is "2026", a calendar quarter "Q1 2026" ("T1 2026"
// in Spanish), anything else the two dates. Dates are "YYYY-MM-DD" strings and are
// read as plain calendar days, never converted through a time zone.

import type { Copy, Locale } from "@/lib/copy";

type Parts = { y: number; m: number; d: number };

function parts(iso: string): Parts {
  const [y, m, d] = iso.split("-").map(Number);
  return { y, m, d };
}

function lastDay(y: number, m: number): number {
  return new Date(Date.UTC(y, m, 0)).getUTCDate(); // day 0 of the next month
}

/** "2 Nov 2026" / "2 nov 2026", read as a calendar day (UTC, so it never shifts). */
export function formatDay(iso: string, locale: Locale): string {
  const { y, m, d } = parts(iso);
  return new Intl.DateTimeFormat(locale === "es" ? "es-ES" : "en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(y, m - 1, d)));
}

/** A stored time ("2026-12-09T10:31:00Z") as the person's local day: "9 Dec 2026". */
export function formatMoment(iso: string, locale: Locale): string {
  return new Intl.DateTimeFormat(locale === "es" ? "es-ES" : "en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(iso));
}

/** The label for a period, or null when the case has none. */
export function periodLabel(
  start: string | null,
  end: string | null,
  t: Copy,
  locale: Locale,
): string | null {
  if (!start || !end) return null;
  const a = parts(start);
  const b = parts(end);
  if (a.y === b.y && a.d === 1 && b.d === lastDay(b.y, b.m)) {
    if (a.m === 1 && b.m === 12) return String(a.y);
    if ((a.m - 1) % 3 === 0 && b.m === a.m + 2) return t.periodQuarter((a.m + 2) / 3, a.y);
  }
  if (start === end) return formatDay(start, locale);
  return `${formatDay(start, locale)} – ${formatDay(end, locale)}`;
}

/** Every calendar year a period touches (a case belongs to each of them). */
export function periodYears(start: string | null, end: string | null): number[] {
  if (!start || !end) return [];
  const out = [];
  for (let y = parts(start).y; y <= parts(end).y; y++) out.push(y);
  return out;
}
