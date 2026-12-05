import Link from "next/link";
import { Suspense } from "react";
import CaseView from "@/components/CaseView";
import { t } from "@/lib/copy";

export const metadata = { title: `${t.casesTitle} · ${t.appName}` };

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
        <Link href="/cases">{t.backToCases}</Link>
      </p>
      <Suspense fallback={<p>{t.checking}</p>}>
        <Case params={params} />
      </Suspense>
    </main>
  );
}
