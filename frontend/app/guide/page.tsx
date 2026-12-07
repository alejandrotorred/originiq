import GuideView from "@/components/GuideView";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.guideTitle} · ${copy.en.appName}` };

export default function GuidePage() {
  return (
    <main className="container wide">
      <h1><Text k="guideTitle" /></h1>
      <p className="tagline"><Text k="guideIntro" /></p>
      <GuideView />
    </main>
  );
}
