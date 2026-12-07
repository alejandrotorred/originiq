import Link from "next/link";
import DocumentsPanel from "@/components/DocumentsPanel";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.documentsTitle} · ${copy.en.appName}` };

export default function DocumentsPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/"><Text k="backHome" /></Link>
      </p>
      <h1><Text k="documentsTitle" /></h1>
      <p className="tagline"><Text k="documentsIntro" /></p>
      <DocumentsPanel />
    </main>
  );
}
