import Link from "next/link";
import CasesPanel from "@/components/CasesPanel";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.casesTitle} · ${copy.en.appName}` };

export default function CasesPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/"><Text k="backHome" /></Link>
      </p>
      <h1><Text k="casesTitle" /></h1>
      <p className="tagline"><Text k="casesIntro" /></p>
      <CasesPanel />
    </main>
  );
}
