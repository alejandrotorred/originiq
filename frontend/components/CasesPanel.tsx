"use client";

// The Cases screen (Stage 8.5 step 6): page header with "New case", a search
// box, a period filter by year (D-054), "Show archived" (D-055), the case list
// with what each case still needs, and the new-case form (opened from the header
// so the list comes first).

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import {
  createCase,
  listCases,
  listProducts,
  listSuppliers,
  type CaseSummary,
  type ProductSummary,
  type SupplierSummary,
} from "@/lib/api";
import { useLocale, useT } from "@/lib/i18n";
import { periodLabel, periodYears } from "@/lib/period";
import { errorText, useWorkspace } from "@/lib/useWorkspace";
import { Badge, EmptyState, PageHeader, SEVERITY_TONE } from "@/components/ui";

export default function CasesPanel() {
  const t = useT();
  const locale = useLocale();
  const router = useRouter();
  const { workspace, error: workspaceError } = useWorkspace();
  const [cases, setCases] = useState<CaseSummary[] | null>(null);
  const [suppliers, setSuppliers] = useState<SupplierSummary[]>([]);
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [title, setTitle] = useState("");
  const [supplierId, setSupplierId] = useState("");
  const [productId, setProductId] = useState("");
  const [busy, setBusy] = useState(false);
  const [creating, setCreating] = useState(false);
  const [query, setQuery] = useState("");
  const [periodStart, setPeriodStart] = useState("");
  const [periodEnd, setPeriodEnd] = useState("");
  // "" = all periods, "none" = cases without one, otherwise a year such as "2026".
  const [year, setYear] = useState("");
  const [withArchived, setWithArchived] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!workspace) return;
    Promise.all([listCases(workspace.id, withArchived), listSuppliers(workspace.id), listProducts(workspace.id)])
      .then(([c, s, p]) => {
        setCases(c);
        setSuppliers(s.items);
        setProducts(p.items);
      })
      .catch((err) => setError(errorText(err)));
  }, [workspace, withArchived]);

  const years = useMemo(
    () =>
      [...new Set((cases ?? []).flatMap((c) => periodYears(c.period_start, c.period_end)))].sort((a, b) => b - a),
    [cases],
  );

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!workspace || !title.trim()) return;
    if (!periodStart !== !periodEnd) {
      setError(t.periodNeedsBoth);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const created = await createCase(workspace.id, {
        title: title.trim(),
        supplier_id: supplierId || undefined,
        product_id: productId || undefined,
        period_start: periodStart || undefined,
        period_end: periodEnd || undefined,
      });
      router.push(`/cases/${created.id}`);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  const header = (
    <PageHeader
      title={t.casesTitle}
      lead={t.casesIntro}
      actions={
        workspace && !creating ? (
          <button type="button" onClick={() => setCreating(true)}>
            {t.caseNewTitle}
          </button>
        ) : undefined
      }
    />
  );
  if (workspace === undefined) {
    return (
      <>
        {header}
        <p>{t.checking}</p>
      </>
    );
  }
  const shownError = error ?? workspaceError;

  // Search on what a person remembers: the title, the supplier, the product or the period.
  const q = query.trim().toLowerCase();
  const label = (c: CaseSummary) => periodLabel(c.period_start, c.period_end, t, locale);
  const shown = (cases ?? []).filter(
    (c) =>
      (!year ||
        (year === "none" ? !c.period_start : periodYears(c.period_start, c.period_end).includes(Number(year)))) &&
      (!q ||
        [c.title, c.supplier?.supplier_code, c.supplier?.legal_name, c.product?.sku, c.product?.name, label(c)]
          .filter(Boolean)
          .some((v) => v!.toLowerCase().includes(q))),
  );

  return (
    <div className="stack">
      <div>{header}</div>
      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}
      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && creating && (
        <form className="card new-case" onSubmit={onCreate}>
          <h2>{t.caseNewTitle}</h2>
          <div className="form-row">
            <label className="field">
              <span>{t.caseTitleLabel}</span>
              <input value={title} maxLength={300} autoFocus onChange={(e) => setTitle(e.target.value)} />
            </label>
            <label className="field">
              <span>{t.caseSupplierLabel}</span>
              <select value={supplierId} onChange={(e) => setSupplierId(e.target.value)}>
                <option value="">{t.caseNone}</option>
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.supplier_code} · {s.legal_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>{t.caseProductLabel}</span>
              <select value={productId} onChange={(e) => setProductId(e.target.value)}>
                <option value="">{t.caseNone}</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} · {p.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <p className="muted compact">{t.periodOptional}</p>
          <div className="form-row">
            <label className="field">
              <span>{t.periodStart}</span>
              <input type="date" value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} />
            </label>
            <label className="field">
              <span>{t.periodEnd}</span>
              <input
                type="date"
                value={periodEnd}
                min={periodStart || undefined}
                onChange={(e) => setPeriodEnd(e.target.value)}
              />
            </label>
          </div>
          <div className="actions top">
            <button type="submit" disabled={!title.trim() || busy}>
              {busy ? t.caseCreating : t.caseCreate}
            </button>
            <button type="button" className="secondary" onClick={() => setCreating(false)}>
              {t.casesCancel}
            </button>
          </div>
        </form>
      )}

      {workspace && cases && (
        <section className="card" aria-label={t.casesTitle}>
          {cases.length === 0 && !withArchived ? (
            <EmptyState
              title={t.casesEmpty}
              action={
                <button type="button" onClick={() => setCreating(true)}>
                  {t.caseNewTitle}
                </button>
              }
            >
              {t.casesDemoHint}
            </EmptyState>
          ) : (
            <>
              <div className="list-tools">
                <label className="sr-only" htmlFor="case-search">
                  {t.casesSearch}
                </label>
                <input
                  id="case-search"
                  type="search"
                  placeholder={t.casesSearch}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                <label className="sr-only" htmlFor="case-period-filter">
                  {t.periodFilter}
                </label>
                <select id="case-period-filter" value={year} onChange={(e) => setYear(e.target.value)}>
                  <option value="">{t.periodFilterAll}</option>
                  {years.map((y) => (
                    <option key={y} value={String(y)}>
                      {y}
                    </option>
                  ))}
                  <option value="none">{t.periodFilterNone}</option>
                </select>
                <label className="check-inline">
                  <input type="checkbox" checked={withArchived} onChange={(e) => setWithArchived(e.target.checked)} />
                  {t.casesShowArchived}
                </label>
                <span className="muted" role="status">
                  {t.casesCount(shown.length, cases.length)}
                </span>
              </div>
              {shown.length === 0 ? (
                <p className="muted">{t.casesNoMatch}</p>
              ) : (
                <div className="scroll">
                  <table className="grid case-list" data-testid="cases">
                    <thead>
                      <tr>
                        <th>{t.caseColTitle}</th>
                        <th className="num">{t.caseColDocs}</th>
                        <th className="num">{t.caseColPending}</th>
                        <th>{t.caseColFlags}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {shown.map((c) => (
                        <tr key={c.id}>
                          <td>
                            <span className="case-list-meta">
                              <Link href={`/cases/${c.id}`} className="case-list-title">
                                {c.title}
                              </Link>
                              {c.archived_at && <Badge tone="low">{t.caseArchivedBadge}</Badge>}
                            </span>
                            <div className="muted">
                              {c.supplier ? `${c.supplier.supplier_code} · ${c.supplier.legal_name}` : t.caseNoSubject}
                              {" · "}
                              {c.product ? `${c.product.sku} · ${c.product.name}` : t.caseNoSubject}
                              {label(c) && ` · ${t.periodLabel}: ${label(c)}`}
                            </div>
                          </td>
                          <td className="num">{c.document_count}</td>
                          <td className="num">
                            {c.pending_matches > 0 ? <Badge tone="medium">{c.pending_matches}</Badge> : "0"}
                          </td>
                          <td>
                            {c.open_flags === 0 ? (
                              <span className="muted">{t.casesNoFlags}</span>
                            ) : (
                              <div className="badge-row">
                                {(["high", "medium", "low", "info"] as const).map((sev) =>
                                  c.flags_by_severity[sev] ? (
                                    <Badge key={sev} tone={SEVERITY_TONE[sev]}>
                                      {c.flags_by_severity[sev]} {t.severities[sev].toLowerCase()}
                                    </Badge>
                                  ) : null,
                                )}
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
