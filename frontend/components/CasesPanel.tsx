"use client";

// List the investigation cases and create a new one.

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

  if (workspace === undefined) return <p>{t.checking}</p>;
  const shownError = error ?? workspaceError;

  return (
    <div className="stack">
      {shownError && (
        <p className="alert" role="alert">
          {t.importErrorPrefix} {shownError}
        </p>
      )}
      {workspace === null && <p className="alert">{t.importNoWorkspace}</p>}

      {workspace && cases && (
        <section className="card" aria-labelledby="case-list-heading">
          <h2 id="case-list-heading">{t.casesTitle}</h2>
          {cases.length === 0 ? (
            <p>
              {t.casesEmpty} <span className="muted">{t.casesDemoHint}</span>
            </p>
          ) : (
            <div className="scroll">
              <table className="grid" data-testid="cases">
                <thead>
                  <tr>
                    <th>{t.caseColTitle}</th>
                    <th>{t.caseColSupplier}</th>
                    <th>{t.caseColProduct}</th>
                    <th>{t.caseColDocs}</th>
                    <th>{t.caseColPending}</th>
                    <th>{t.caseColClaims}</th>
                    <th>{t.caseColFlags}</th>
                  </tr>
                </thead>
                <tbody>
                  {cases.map((c) => (
                    <tr key={c.id}>
                      <td>
                        <Link href={`/cases/${c.id}`}>{c.title}</Link>
                      </td>
                      <td>{c.supplier ? `${c.supplier.supplier_code} · ${c.supplier.legal_name}` : "—"}</td>
                      <td>{c.product ? `${c.product.sku} · ${c.product.name}` : "—"}</td>
                      <td>{c.document_count}</td>
                      <td>
                        {c.pending_matches > 0 ? (
                          <span className="pill pill-warn">{c.pending_matches}</span>
                        ) : (
                          0
                        )}
                      </td>
                      <td>{c.claim_count}</td>
                      <td>
                        {c.open_flags}
                        {(["high", "medium"] as const).map((s) =>
                          c.flags_by_severity[s] ? (
                            <span key={s} className={`pill ${s === "high" ? "pill-bad" : "pill-warn"} spaced`}>
                              {c.flags_by_severity[s]} {t.severities[s].toLowerCase()}
                            </span>
                          ) : null,
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {workspace && (
        <form className="card" onSubmit={onCreate}>
          <h2>{t.caseNewTitle}</h2>
          <label className="field">
            <span>{t.caseTitleLabel}</span>
            <input value={title} maxLength={300} onChange={(e) => setTitle(e.target.value)} />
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
          <button type="submit" disabled={!title.trim() || busy}>
            {busy ? t.caseCreating : t.caseCreate}
          </button>
        </form>
      )}
    </div>
  );
}
