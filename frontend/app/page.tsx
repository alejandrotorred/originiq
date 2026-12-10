import DemoResetCard from "@/components/DemoResetCard";
import HealthCard from "@/components/HealthCard";
import Text from "@/components/Text";
import TodayView from "@/components/TodayView";
import WorkFlow from "@/components/WorkFlow";

export default function Home() {
  return (
    <main className="container wide">
      {/* TodayView draws the welcome block and the "Today" title too. */}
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
