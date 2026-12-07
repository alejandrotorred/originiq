"use client";

// "How it works": who uses the tool, where the data comes from, a normal day.

import Link from "next/link";
import { useT } from "@/lib/i18n";

export default function GuideView() {
  const t = useT();
  return (
    <div className="stack guide">
      <section className="card">
        <h2>{t.guideWhoTitle}</h2>
        <p>{t.guideWho}</p>
      </section>

      <section>
        <h2>{t.guideSourcesTitle}</h2>
        <div className="two-col">
          {t.guideSources.map((s) => (
            <div key={s.title} className="card">
              <h3>{s.title}</h3>
              <p>{s.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="card">
        <h2>{t.guideDayTitle}</h2>
        <ol className="day-steps">
          {t.guideDay.map((s) => (
            <li key={s.title}>
              <strong>{s.title}</strong>
              <p>{s.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="card example">
        <h2>{t.guideExampleTitle}</h2>
        <p>{t.guideExample}</p>
      </section>

      <div className="two-col">
        <section className="card">
          <h2>{t.guideNotTitle}</h2>
          <ul>
            {t.guideNot.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>
        <section className="card">
          <h2>{t.guideWordsTitle}</h2>
          <dl className="words">
            {t.guideWords.map((w) => (
              <div key={w.term}>
                <dt>{w.term}</dt>
                <dd>{w.meaning}</dd>
              </div>
            ))}
          </dl>
        </section>
      </div>

      <p className="cta">
        <Link href="/">{t.guideStart}</Link>
      </p>
    </div>
  );
}
