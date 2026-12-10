"use client";

// The Cases screen (Stage 8.5 step 6): page header with "New case", a search
// box, the case list with what each case still needs, and the new-case form
// (opened from the header so the list comes first).

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  createCase,
  listCases,
  listProducts,
  listSuppliers,
  type CaseSummary,
  type ProductSummary,
  type SupplierSummary,
} from "@/lib/api";
import { useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";
import { Badge, EmptyState, PageHeader, SEVERITY_TONE } from "@/components/ui";

export default function CasesPanel() {
  const t = useT();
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
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!workspace) return;
    Promise.all([listCases(workspace.id), listSuppliers(workspace.id), listProducts(workspace.id)])
      .then(([c, s, p]) => {
        setCases(c);
        setSuppliers(s.items);
        setProducts(p.items);
      })
      .catch((err) => setError(errorText(err)));
  }, [workspace]);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!workspace || !title.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const created = await createCase(workspace.id, {
        title: title.trim(),
        supplier_id: supplierId || undefined,
        product_id: productId || undefined,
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

  // Search on what a person remembers: the title, the supplier or the product.
  const q = query.trim().toLowerCase();
  const shown = (cases ?? []).filter(
    (c) =>
      !q ||
      [c.title, c.supplier?.supplier_code, c.supplier?.legal_name, c.product?.sku, c.product?.name]
        .filter(Boolean)
        .some((v) => v!.toLowerCase().includes(q)),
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
          {cases.length === 0 ? (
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
                            <Link href={`/cases/${c.id}`} className="case-list-title">
                              {c.title}
                            </Link>
                            <div className="muted">
                              {c.supplier ? `${c.supplier.supplier_code} · ${c.supplier.legal_name}` : t.caseNoSubject}
                              {" · "}
                              {c.product ? `${c.product.sku} · ${c.product.name}` : t.caseNoSubject}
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
