import ChecklistView from "@/components/ChecklistView";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.checklistTitle} · ${copy.en.appName}` };

export default function ChecklistPage() {
  return (
    <main className="container wide">
      <ChecklistView />
    </main>
  );
}
