"use client";

// The menu bar on every page (Stage 8.5 step 5, D-053): app name, the six
// places in three groups (Work · Data · Help), and the EN | ES switch.
// The current place is highlighted and marked aria-current for screen readers.
// On narrow screens the groups fold behind a "Menu" button.

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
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

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export default function NavBar() {
  const t = useT();
  const pathname = usePathname() ?? "/";
  const [open, setOpen] = useState(false);
  // Close the phone menu whenever the page changes. Done during render (React's
  // "adjust state when a prop changes" pattern) instead of in an effect.
  const [shownFor, setShownFor] = useState(pathname);
  if (shownFor !== pathname) {
    setShownFor(pathname);
    setOpen(false);
  }

  // Escape closes the phone menu.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link href="/" className="brand">{t.appName}</Link>
        <button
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
