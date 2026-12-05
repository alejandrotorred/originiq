import Link from "next/link";
import { Suspense } from "react";
import DocumentReview from "@/components/DocumentReview";
import { t } from "@/lib/copy";

export const metadata = { title: `${t.documentsTitle} · ${t.appName}` };

type Params = Promise<{ id: string }>;

// The document id is only known at request time. With cacheComponents on, reading
// it must happen inside <Suspense>, so the rest of the page can be built ahead of time.
async function Review({ params }: { params: Params }) {
  const { id } = await params;
  return <DocumentReview documentId={id} />;
}

export default function DocumentReviewPage({ params }: { params: Params }) {
  return (
    <main className="container xwide">
      <p>
        <Link href="/documents">{t.backToDocuments}</Link>
      </p>
      <Suspense fallback={<p>{t.checking}</p>}>
        <Review params={params} />
      </Suspense>
    </main>
  );
}
