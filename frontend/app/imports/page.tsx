import Link from "next/link";
import ImportWizard from "@/components/ImportWizard";
import { t } from "@/lib/copy";

export const metadata = { title: `${t.importTitle} · ${t.appName}` };

export default function ImportsPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/">{t.backHome}</Link>
      </p>
      <h1>{t.importTitle}</h1>
      <p className="tagline">{t.importIntro}</p>
      <ImportWizard />
    </main>
  );
}
