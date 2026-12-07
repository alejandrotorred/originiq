"use client";

import { useEffect } from "react";
import { LOCALES } from "@/lib/copy";
import { setLocale, useLocale, useT } from "@/lib/i18n";

/** EN | ES buttons in the top-right corner. Also keeps <html lang> in step. */
export default function LanguageSwitch() {
  const locale = useLocale();
  const t = useT();

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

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
