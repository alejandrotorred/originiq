import Link from "next/link";
import { Suspense } from "react";
import CaseView from "@/components/CaseView";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.casesTitle} · ${copy.en.appName}` };

type Params = Promise<{ id: string }>;

// Same pattern as the document page: read the dynamic id inside <Suspense>.
async function Case({ params }: { params: Params }) {
  const { id } = await params;
  return <CaseView caseId={id} />;
}

export default function CasePage({ params }: { params: Params }) {
  return (
    <main className="container xwide">
      <p>
        <Link href="/cases"><Text k="backToCases" /></Link>
      </p>
      <Suspense fallback={<p><Text k="checking" /></p>}>
        <Case params={params} />
      </Suspense>
    </main>
  );
}
