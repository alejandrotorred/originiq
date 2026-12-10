"use client";

// "Who says what" (D-053, from design B): one row per question, one column per
// source (each document, then your own records). A cell that disagrees with
// another source on the same row is marked in red AND with the word "Conflict",
// so it does not rely on colour alone. Every value links to where it was found.
// It only shows the statements the backend built; it never decides anything.

import Link from "next/link";
import type { Claim, ClaimType, DocumentSummary } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { Badge, type Tone } from "@/components/ui";

// The questions, most important first. Operating country is shown only when a
// source states it.
const ROWS: ClaimType[] = [
  "declared_origin",
  "manufacturer",
  "manufacturing_country",
  "ship_from_country",
  "hq_country",
  "operating_country",
];

const MASTER = "master";

type RowResult = "conflict" | "agree" | "one" | "none";
const RESULT_TONE: Record<RowResult, Tone> = { conflict: "high", agree: "ok", one: "low", none: "low" };

function isConflict(claim: Claim): boolean {
  return claim.evidence.some((ev) => ev.relation === "contradicts");
}

function rowResult(claims: Claim[]): RowResult {
  if (claims.length === 0) return "none";
  if (claims.some(isConflict)) return "conflict";
  return new Set(claims.map((c) => c.source.document_id ?? MASTER)).size > 1 ? "agree" : "one";
}

function Value({ claim }: { claim: Claim }) {
  const t = useT();
  const kind =
    claim.claim_type === "declared_origin" && claim.origin_kind && claim.origin_kind !== "not_stated"
      ? claim.origin_kind === "preferential" && claim.preference_agreement
        ? `${t.originKinds[claim.origin_kind]} · ${claim.preference_agreement}`
        : t.originKinds[claim.origin_kind]
      : null;
  const text = (
    <>
      <span className="who-value">{claim.value}</span>
      {claim.value_as_printed && claim.value_as_printed !== claim.value && (
        <span className="muted"> “{claim.value_as_printed}”</span>
      )}
    </>
  );
  return (
    <div className="who-claim" title={claim.source.label}>
      {claim.source.document_id ? <Link href={`/documents/${claim.source.document_id}`}>{text}</Link> : text}
      {kind && <div className="muted" data-testid="origin-kind">{kind}</div>}
      <div className="muted">{t.pictureBy(claim.asserted_by, claim.asserted_on)}</div>
    </div>
  );
}

export default function WhoSaysWhat({ claims, documents }: { claims: Claim[]; documents: DocumentSummary[] }) {
  const t = useT();
  if (claims.length === 0) return <p>{t.pictureEmpty}</p>;

  // Columns: the case's documents that state something, in the case's order, then your records.
  const used = new Set(claims.map((c) => c.source.document_id ?? MASTER));
  const columns = [
    ...documents.filter((d) => used.has(d.id)).map((d) => ({ key: d.id, label: d.file_name })),
    // A statement from a document no longer in the case still gets a column.
    ...[...used]
      .filter((k) => k !== MASTER && !documents.some((d) => d.id === k))
      .map((k) => ({ key: k, label: claims.find((c) => c.source.document_id === k)?.source.label ?? k })),
    ...(used.has(MASTER) ? [{ key: MASTER, label: t.whoYourRecords }] : []),
  ];
  const rows = ROWS.filter((r) => r !== "operating_country" || claims.some((c) => c.claim_type === r));
  const kindsNote = claims.some((c) => c.origin_kind === "preferential");

  return (
    <>
      <div className="scroll">
        <table className="grid who-grid" data-testid="origin-picture">
          <thead>
            <tr>
              <th scope="col">{t.whoQuestion}</th>
              <th scope="col">{t.whoResult}</th>
              {columns.map((c) => (
                <th key={c.key} scope="col" className="who-source">{c.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const rowClaims = claims.filter((c) => c.claim_type === row);
              const result = rowResult(rowClaims);
              return (
                <tr key={row} data-claim-type={row}>
                  <th scope="row">{t.claimLabels[row]}</th>
                  <td>
                    <Badge tone={RESULT_TONE[result]}>{t.whoResults[result]}</Badge>
                  </td>
                  {columns.map((col) => {
                    const cell = rowClaims.filter((c) => (c.source.document_id ?? MASTER) === col.key);
                    const conflict = cell.some(isConflict);
                    return (
                      <td key={col.key} className={conflict ? "who-conflict" : undefined}>
                        {cell.length === 0 ? (
                          <span className="muted">{t.whoNotStated}</span>
                        ) : (
                          cell.map((c) => <Value key={c.id} claim={c} />)
                        )}
                        {conflict && (
                          <div className="who-conflict-tag">
                            <span aria-hidden="true">≠ </span>
                            {t.whoConflict}
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {kindsNote && <p className="note compact">{t.pictureKindsNote}</p>}
    </>
  );
}
