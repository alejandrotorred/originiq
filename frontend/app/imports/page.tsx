import Link from "next/link";
import ImportWizard from "@/components/ImportWizard";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.importTitle} · ${copy.en.appName}` };

export default function ImportsPage() {
  return (
    <main className="container wide">
      <p>
        <Link href="/"><Text k="backHome" /></Link>
      </p>
      <h1><Text k="importTitle" /></h1>
      <p className="tagline"><Text k="importIntro" /></p>
      <ImportWizard />
    </main>
  );
}
