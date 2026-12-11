"use client";

// The menu bar on every page (Stage 8.5 step 5, D-053): app name, the six
// places in three groups (Work · Data · Help), and the EN | ES switch.
// The current place is highlighted and marked aria-current for screen readers.
// On narrow screens the groups fold behind a "Menu" button.

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import LanguageSwitch from "@/components/LanguageSwitch";
import type { TextKey } from "@/components/Text";
import { useT } from "@/lib/i18n";

type NavLink = { href: string; label: TextKey };

// Daily work first, then the data you feed in, then help.
const GROUPS: { label: TextKey; links: NavLink[] }[] = [
  {
    label: "navGroupWork",
    links: [
      { href: "/", label: "navToday" },
      { href: "/checklist", label: "navChecklist" },
      { href: "/cases", label: "navCases" },
    ],
  },
  {
    label: "navGroupData",
    links: [
      { href: "/documents", label: "navDocuments" },
      { href: "/imports", label: "navImport" },
    ],
  },
  { label: "navGroupHelp", links: [{ href: "/guide", label: "navGuide" }] },
];

/** Three sources (documents, records) converging on one origin: what OriginIQ does. */
function BrandMark() {
  return (
    <svg className="brand-mark" aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="none">
      <path d="M4 4.5 15 11M4 11h11M4 17.5 15 11" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" opacity="0.45" />
      <circle cx="4" cy="4.5" r="2" fill="currentColor" opacity="0.6" />
      <circle cx="4" cy="11" r="2" fill="currentColor" opacity="0.6" />
      <circle cx="4" cy="17.5" r="2" fill="currentColor" opacity="0.6" />
      <circle cx="16" cy="11" r="4.25" fill="currentColor" />
      <circle cx="16" cy="11" r="1.6" fill="#fff" />
    </svg>
  );
}

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export default function NavBar() {
  const t = useT();
  const pathname = usePathname() ?? "/";
  const [open, setOpen] = useState(false);
  const toggleRef = useRef<HTMLButtonElement>(null);
  // Close the phone menu whenever the page changes. Done during render (React's
  // "adjust state when a prop changes" pattern) instead of in an effect.
  const [shownFor, setShownFor] = useState(pathname);
  if (shownFor !== pathname) {
    setShownFor(pathname);
    setOpen(false);
  }

  // Escape closes the phone menu and puts keyboard focus back on the Menu
  // button (the focused link is about to be hidden, which would drop focus to
  // the top of the page).
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      toggleRef.current?.focus();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link href="/" className="brand">
          <BrandMark />
          {t.appName}
        </Link>
        <button
          ref={toggleRef}
          type="button"
          className="nav-toggle secondary small-btn"
          aria-expanded={open}
          aria-controls="main-menu"
          onClick={() => setOpen((v) => !v)}
        >
          <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
            {open ? <path d="M4 4l8 8M12 4l-8 8" /> : <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" />}
          </svg>
          {t.navMenu}
        </button>
        <nav id="main-menu" aria-label={t.navLabel} className={open ? "nav-open" : undefined}>
          {GROUPS.map((group) => (
            <div key={group.label} className="nav-group">
              {/* Visible only in the phone menu; on desktop thin lines split the groups. */}
              <span className="nav-group-label" id={`nav-${group.label}`}>{t[group.label]}</span>
              <ul className="nav-links" aria-labelledby={`nav-${group.label}`}>
                {group.links.map(({ href, label }) => {
                  const active = isActive(pathname, href);
                  return (
                    <li key={href}>
                      <Link href={href} className={active ? "active" : undefined} aria-current={active ? "page" : undefined}>
                        {t[label]}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>
        <LanguageSwitch />
      </div>
    </header>
  );
}
