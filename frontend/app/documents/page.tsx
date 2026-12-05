import Link from "next/link";
import DocumentsPanel from "@/components/DocumentsPanel";
import { t } from "@/lib/copy";

export const metadata = { title: `${t.documentsTitle} · ${t.appName}` };

export default function DocumentsPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/">{t.backHome}</Link>
      </p>
      <h1>{t.documentsTitle}</h1>
      <p className="tagline">{t.documentsIntro}</p>
      <DocumentsPanel />
    </main>
  );
}
