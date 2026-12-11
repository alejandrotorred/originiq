import GuideView from "@/components/GuideView";
import Text from "@/components/Text";
import { PageHeader } from "@/components/ui";
import { copy } from "@/lib/copy";

export const metadata = { title: `${copy.en.guideTitle} · ${copy.en.appName}` };

export default function GuidePage() {
  return (
    <main id="main" className="container wide">
      <PageHeader title={<Text k="guideTitle" />} lead={<Text k="guideIntro" />} />
      <GuideView />
    </main>
  );
}
