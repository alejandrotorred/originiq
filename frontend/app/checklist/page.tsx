import ChecklistView from "@/components/ChecklistView";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.checklistTitle} · ${copy.en.appName}` };

export default function ChecklistPage() {
  return (
    <main className="container wide">
      <h1><Text k="checklistTitle" /></h1>
      <p className="tagline"><Text k="checklistIntro" /></p>
      <ChecklistView />
    </main>
  );
}
