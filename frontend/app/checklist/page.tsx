import { Suspense } from "react";
import ChecklistView from "@/components/ChecklistView";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.checklistTitle} · ${copy.en.appName}` };

type Search = Promise<{ supplier?: string | string[] }>;

// ?supplier=<id> shows one supplier only (the link from a case page). With
// cacheComponents on, the address must be read inside <Suspense>, like the
// document and case pages.
async function View({ searchParams }: { searchParams: Search }) {
  const { supplier } = await searchParams;
  return <ChecklistView initialSupplier={typeof supplier === "string" ? supplier : ""} />;
}

export default function ChecklistPage({ searchParams }: { searchParams: Search }) {
  return (
    <main id="main" className="container wide">
      <Suspense fallback={<p><Text k="checking" /></p>}>
        <View searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
