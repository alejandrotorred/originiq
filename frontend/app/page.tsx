import DemoResetCard from "@/components/DemoResetCard";
import HealthCard from "@/components/HealthCard";
import Text from "@/components/Text";
import TodayView from "@/components/TodayView";
import WorkFlow from "@/components/WorkFlow";

export default function Home() {
  return (
    <main className="container wide">
      <h1><Text k="todayTitle" /></h1>
      <p className="tagline"><Text k="todayIntro" /></p>
      <div className="stack">
        <TodayView />
        <WorkFlow />
        <details className="system">
          <summary><Text k="todaySystem" /></summary>
          <div className="stack">
            <HealthCard />
            <DemoResetCard />
          </div>
        </details>
      </div>
    </main>
  );
}
