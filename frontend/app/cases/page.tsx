import Link from "next/link";
import CasesPanel from "@/components/CasesPanel";
import { t } from "@/lib/copy";

export const metadata = { title: `${t.casesTitle} · ${t.appName}` };

export default function CasesPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/">{t.backHome}</Link>
      </p>
      <h1>{t.casesTitle}</h1>
      <p className="tagline">{t.casesIntro}</p>
      <CasesPanel />
    </main>
  );
}
