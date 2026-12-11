import CasesPanel from "@/components/CasesPanel";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.casesTitle} · ${copy.en.appName}` };

export default function CasesPage() {
  return (
    <main id="main" className="container wide">
      <CasesPanel />
    </main>
  );
}
