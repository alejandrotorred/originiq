import Link from "next/link";
import { Suspense } from "react";
import DocumentReview from "@/components/DocumentReview";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.documentsTitle} · ${copy.en.appName}` };

type Params = Promise<{ id: string }>;
type Search = Promise<{ field?: string | string[] }>;

// The document id is only known at request time. With cacheComponents on, reading
// it must happen inside <Suspense>, so the rest of the page can be built ahead of time.
// ?field=<extraction id> selects that field (used by links from flag evidence).
async function Review({ params, searchParams }: { params: Params; searchParams: Search }) {
  const { id } = await params;
  const { field } = await searchParams;
  return <DocumentReview documentId={id} focusField={typeof field === "string" ? field : undefined} />;
}

export default function DocumentReviewPage({ params, searchParams }: { params: Params; searchParams: Search }) {
  return (
    <main className="container xwide">
      <p>
        <Link href="/documents"><Text k="backToDocuments" /></Link>
      </p>
      <Suspense fallback={<p><Text k="checking" /></p>}>
        <Review params={params} searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
