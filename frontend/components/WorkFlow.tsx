"use client";

// The four steps of the work, as a row of links. Shown on the Today screen.

import Link from "next/link";
import { useT } from "@/lib/i18n";

export default function WorkFlow() {
  const t = useT();
  return (
    <section>
      <h2>{t.todayFlowTitle}</h2>
      <ol className="flow">
        {t.todayFlow.map((step) => (
          <li key={step.title}>
            <Link href={step.href} className="flow-step">
              <strong>{step.title}</strong>
              <span>{step.body}</span>
            </Link>
          </li>
        ))}
      </ol>
      <p className="note compact">
        <Link href="/guide">{t.todayGuideLink}</Link>
      </p>
    </section>
  );
}
