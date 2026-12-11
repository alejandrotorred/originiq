import ImportWizard from "@/components/ImportWizard";
import Text from "@/components/Text";
import { PageHeader } from "@/components/ui";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.importTitle} · ${copy.en.appName}` };

export default function ImportsPage() {
  return (
    <main id="main" className="container wide">
      <PageHeader title={<Text k="importTitle" />} lead={<Text k="importIntro" />} />
      <ImportWizard />
    </main>
  );
}
