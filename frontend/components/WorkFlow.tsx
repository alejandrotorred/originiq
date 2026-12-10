"use client";

// The four steps of the work, as a short numbered list of links. Shown in the
// side column of the Today screen; the full walk-through is on "How it works".

import Link from "next/link";
import { Card } from "@/components/ui";
import { useT } from "@/lib/i18n";

export default function WorkFlow() {
  const t = useT();
  return (
    <Card title={t.todayFlowTitle}>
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
    </Card>
  );
}
