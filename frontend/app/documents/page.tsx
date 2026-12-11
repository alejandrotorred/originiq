import DocumentsPanel from "@/components/DocumentsPanel";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.documentsTitle} · ${copy.en.appName}` };

export default function DocumentsPage() {
  return (
    <main id="main" className="container wide">
      <DocumentsPanel />
    </main>
  );
}
