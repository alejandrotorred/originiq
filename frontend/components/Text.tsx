"use client";

import type { Copy } from "@/lib/copy";
import { useT } from "@/lib/i18n";

/** Keys of the copy object whose value is plain text (not a function or a list). */
export type TextKey = { [K in keyof Copy]: Copy[K] extends string ? K : never }[keyof Copy];

/** One piece of UI text in the active language, for use inside server pages. */
export default function Text({ k }: { k: TextKey }) {
  const t = useT();
  return <>{t[k]}</>;
}
