"use client";

// "How it works": one picture of the flow, who uses the tool, where the data
// comes from, a normal day (each step links to its screen), an example, the
// limits and the words you will see. All text lives in lib/copy.ts.

import Link from "next/link";
import { Card } from "@/components/ui";
import { useT } from "@/lib/i18n";

export default function GuideView() {
  const t = useT();
  const p = t.guidePicture;
  // The two sources are imported on these screens (same links as steps 3 and 4 of the day).
  const sourceLinks = [t.guideDay[2], t.guideDay[3]];
  const sections = [
    { id: "picture", title: t.guidePictureTitle },
    { id: "who", title: t.guideWhoTitle },
    { id: "sources", title: t.guideSourcesTitle },
    { id: "day", title: t.guideDayTitle },
    { id: "example", title: t.guideExampleTitle },
    { id: "limits", title: t.guideNotTitle },
  ];

  return (
    <div className="stack guide">
      <nav className="guide-toc" aria-label={t.guideOnPage}>
        <span className="muted">{t.guideOnPage}:</span>
        {sections.map((s) => (
          <a key={s.id} href={`#${s.id}`}>
            {s.title}
          </a>
        ))}
      </nav>

      {/* The picture: what comes in → what OriginIQ does → what the person does. */}
      <Card id="picture" title={t.guidePictureTitle}>
        <ol className="guide-picture">
          <li className="gp-in">
            <span className="gp-label">{p.inTitle}</span>
            <div className="gp-box">
              <strong>{p.lists}</strong>
              <span>{p.listsBody}</span>
            </div>
            <div className="gp-box">
              <strong>{p.docs}</strong>
              <span>{p.docsBody}</span>
            </div>
          </li>
          <li className="gp-engine">
            <div className="gp-box">
              <strong>{p.engine}</strong>
              <span>{p.engineBody}</span>
            </div>
          </li>
          <li className="gp-you">
            <div className="gp-box">
              <strong>{p.you}</strong>
              <span>{p.youBody}</span>
            </div>
          </li>
        </ol>
      </Card>

      <Card id="who" title={t.guideWhoTitle}>
        <p>{t.guideWho}</p>
      </Card>

      <section id="sources" aria-labelledby="sources-title">
        <h2 id="sources-title">{t.guideSourcesTitle}</h2>
        <div className="two-col">
          {t.guideSources.map((s, i) => (
            <div key={s.title} className="card">
              <h3>{s.title}</h3>
              <p>{s.body}</p>
              {sourceLinks[i] && <Link href={sourceLinks[i].href}>{sourceLinks[i].link} →</Link>}
            </div>
          ))}
        </div>
      </section>

      <Card id="day" title={t.guideDayTitle}>
        <ol className="day-steps">
          {t.guideDay.map((s) => (
            <li key={s.title}>
              <strong>{s.title}</strong>
              <p>{s.body}</p>
              <Link href={s.href} className="day-link">
                {s.link} →
              </Link>
            </li>
          ))}
        </ol>
      </Card>

      <Card id="example" title={t.guideExampleTitle} className="example">
        <p>{t.guideExample}</p>
      </Card>

      <div id="limits" className="two-col">
        <Card title={t.guideNotTitle}>
          <ul>
            {t.guideNot.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </Card>
        <Card title={t.guideWordsTitle}>
          <dl className="words">
            {t.guideWords.map((w) => (
              <div key={w.term}>
                <dt>{w.term}</dt>
                <dd>{w.meaning}</dd>
              </div>
            ))}
          </dl>
        </Card>
      </div>

      <p className="cta">
        <Link href="/" className="button-link">
          {t.guideStart}
        </Link>
      </p>
    </div>
  );
}
