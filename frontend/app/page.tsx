import Link from "next/link";
import DemoResetCard from "@/components/DemoResetCard";
import HealthCard from "@/components/HealthCard";
import Text from "@/components/Text";

export default function Home() {
  return (
    <main className="container">
      <header>
        <h1><Text k="appName" /></h1>
        <p className="tagline"><Text k="tagline" /></p>
      </header>
      <HealthCard />
      <p className="cta">
        <Link href="/imports"><Text k="goToImport" /></Link>
        <br />
        <Link href="/documents"><Text k="goToDocuments" /></Link>
        <br />
        <Link href="/cases"><Text k="goToCases" /></Link>
      </p>
      <DemoResetCard />
      <p className="note"><Text k="stageNote" /></p>
    </main>
  );
}
