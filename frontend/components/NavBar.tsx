"use client";

// The menu bar on every page: app name, the six places, and the EN | ES switch.
// The current place is highlighted (and marked aria-current for screen readers).

import Link from "next/link";
import { usePathname } from "next/navigation";
import LanguageSwitch from "@/components/LanguageSwitch";
import type { TextKey } from "@/components/Text";
import { useT } from "@/lib/i18n";

const LINKS: { href: string; label: TextKey }[] = [
  { href: "/", label: "navToday" },
  { href: "/checklist", label: "navChecklist" },
  { href: "/cases", label: "navCases" },
  { href: "/documents", label: "navDocuments" },
  { href: "/imports", label: "navImport" },
  { href: "/guide", label: "navGuide" },
];

function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export default function NavBar() {
  const t = useT();
  const pathname = usePathname() ?? "/";
  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link href="/" className="brand">{t.appName}</Link>
        <nav aria-label={t.navLabel}>
          <ul className="nav-links">
            {LINKS.map(({ href, label }) => {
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
        </nav>
        <LanguageSwitch />
      </div>
    </header>
  );
}
