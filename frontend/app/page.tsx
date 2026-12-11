import DemoResetCard from "@/components/DemoResetCard";
import HealthCard from "@/components/HealthCard";
import Text from "@/components/Text";
import TodayView from "@/components/TodayView";

export default function Home() {
  return (
    <main id="main" className="container wide">
      {/* TodayView draws the welcome block, the "Today" title and the side column too. */}
      <div className="stack">
        <TodayView />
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
