"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import type { TextKey } from "@/components/Text";
import { type Copy, LOCALES } from "@/lib/copy";
import { setLocale, useLocale, useT } from "@/lib/i18n";

// Browser tab title per fixed page. The server writes these in English
// (metadata); this puts them in the chosen language. Case and document pages
// are left out: they name the case or file themselves.
const PAGE_TITLES: Record<string, TextKey> = {
  "/cases": "casesTitle",
  "/checklist": "checklistTitle",
  "/documents": "documentsTitle",
  "/imports": "importTitle",
  "/guide": "guideTitle",
};

export function pageTitle(pathname: string, t: Copy): string | null {
  if (pathname === "/") return t.appName;
  const key = PAGE_TITLES[pathname];
  return key ? `${t[key]} · ${t.appName}` : null;
}

/** EN | ES buttons in the top-right corner. Also keeps <html lang> and the
 * tab title of fixed pages in step with the chosen language. */
export default function LanguageSwitch() {
  const locale = useLocale();
  const t = useT();
  const pathname = usePathname() ?? "/";

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    const title = pageTitle(pathname, t);
    if (title) document.title = title;
  }, [pathname, t]);

  return (
    <div className="lang-switch" role="group" aria-label={t.languageLabel}>
      {LOCALES.map((code) => (
        <button
          key={code}
          type="button"
          lang={code}
          aria-pressed={code === locale}
          className={code === locale ? "active" : undefined}
          onClick={() => setLocale(code)}
        >
          {code.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
