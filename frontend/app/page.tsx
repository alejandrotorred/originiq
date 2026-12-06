import Link from "next/link";
import DemoResetCard from "@/components/DemoResetCard";
import HealthCard from "@/components/HealthCard";
import { t } from "@/lib/copy";

export default function Home() {
  return (
    <main className="container">
      <header>
        <h1>{t.appName}</h1>
        <p className="tagline">{t.tagline}</p>
      </header>
      <HealthCard />
      <p className="cta">
        <Link href="/imports">{t.goToImport}</Link>
        <br />
        <Link href="/documents">{t.goToDocuments}</Link>
        <br />
        <Link href="/cases">{t.goToCases}</Link>
      </p>
      <DemoResetCard />
      <p className="note">{t.stageNote}</p>
    </main>
  );
}
