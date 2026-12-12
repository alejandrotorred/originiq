"use client";

// Supplier document checklist (Stage 9.1) and "Ask suppliers" email drafts (9.2).
// The backend works out every status (services/checklist.py); this screen only
// shows it, lets a person add or remove what is required, copy a draft and note
// that they sent it. Nothing is ever emailed from here.

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  addRequirement,
  getChaseList,
  getChecklist,
  listProducts,
  listSuppliers,
  markRequested,
  removeRequirement,
  type ChaseSupplier,
  type Checklist,
  type ChecklistStatus,
  type DocType,
  type ProductSummary,
  type SupplierSummary,
} from "@/lib/api";
import { useLocale, useT } from "@/lib/i18n";
import { errorText, useWorkspace } from "@/lib/useWorkspace";
import { PageHeader } from "@/components/ui";

export const STATUS_PILL: Record<ChecklistStatus, string> = {
  expired: "pill-bad",
  missing: "pill-bad",
  due_soon: "pill-warn",
  no_end_date: "pill-idle",
  ok: "pill-good",
};
const STATUS_TONE: Record<ChecklistStatus, string> = {
  expired: "bad",
  missing: "bad",
  due_soon: "warn",
  no_end_date: "idle",
  ok: "good",
};
const STATUSES: ChecklistStatus[] = ["expired", "missing", "due_soon", "no_end_date", "ok"];
const DOC_TYPES: DocType[] = [
  "origin_declaration",
  "origin_certificate",
  "invoice",
  "tech_sheet",
  "bom",
  "packing_list",
  "other",
];

function day(iso: string): string {
  return new Date(iso).toLocaleDateString();
}

// initialSupplier: a supplier id from the address (/checklist?supplier=<id>), set by
// the case page's "Open the checklist for this supplier" link.
export default function ChecklistView({ initialSupplier = "" }: { initialSupplier?: string }) {
  const t = useT();
  const router = useRouter();
  const locale = useLocale();
  const { workspace, error: wsError } = useWorkspace();
  const [list, setList] = useState<Checklist | null>(null);
  const [chase, setChase] = useState<ChaseSupplier[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierSummary[]>([]);
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    supplier: initialSupplier,
    product: "",
    docType: "origin_declaration",
    note: "",
  });
  // Practice session: the add form sat at the very bottom. It now opens from the header,
  // the new row is highlighted, and the table can be filtered by supplier.
  const [adding, setAdding] = useState(false);
  const [addedId, setAddedId] = useState<string | null>(null);
  // One supplier filter for the whole page: the email drafts and the table.
  const [supplierFilter, setSupplierFilter] = useState(initialSupplier);

  function filterBySupplier(id: string) {
    setSupplierFilter(id);
    // Keep the address in step, so Back and a shared link show the same view.
    router.replace(id ? `/checklist?supplier=${encodeURIComponent(id)}` : "/checklist", { scroll: false });
  }

  const fetchBoth = useCallback(
    () =>
      workspace
        ? Promise.all([getChecklist(workspace.id), getChaseList(workspace.id)])
        : Promise.reject(new Error("no workspace")),
    [workspace],
  );

  async function reload(): Promise<Checklist> {
    const [c, s] = await fetchBoth();
    setList(c);
    setChase(s.suppliers);
    return c;
  }

  useEffect(() => {
    if (!workspace) return;
    // Load again when the language changes: the email drafts are written in it.
    fetchBoth()
      .then(([c, s]) => {
        setList(c);
        setChase(s.suppliers);
      })
      .catch((err) => setError(errorText(err)));
  }, [workspace, fetchBoth, locale]);

  useEffect(() => {
    if (!workspace) return;
    Promise.all([listSuppliers(workspace.id), listProducts(workspace.id)])
      .then(([s, p]) => {
        setSuppliers(s.items);
        setProducts(p.items);
      })
      .catch((err) => setError(errorText(err)));
  }, [workspace]);

  async function run(action: () => Promise<string | null>) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      setNotice(await action());
      await reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  function onAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!workspace || !form.supplier) return;
    run(async () => {
      const { id } = await addRequirement(workspace.id, {
        supplier_id: form.supplier,
        product_id: form.product || undefined,
        doc_type: form.docType as DocType,
        note: form.note.trim() || undefined,
      });
      setForm((f) => ({ ...f, product: "", note: "" }));
      // Say what was added and what its status is now, and point at the row.
      const item = (await reload()).items.find((i) => i.id === id);
      setAddedId(id);
      setSupplierFilter("");
      requestAnimationFrame(() => document.getElementById(`req-${id}`)?.scrollIntoView({ block: "center" }));
      if (!item) return null;
      const status =
        item.days_left !== null
          ? `${t.checklistStatus[item.status]} (${t.checklistDaysLeft(item.days_left)})`
          : t.checklistStatus[item.status];
      return t.checklistAdded(t.docTypes[item.doc_type], `${item.supplier_code} · ${item.supplier_name}`, status);
    });
  }

  function onRemove(id: string) {
    if (!workspace || !window.confirm(t.checklistRemoveConfirm)) return;
    run(async () => {
      await removeRequirement(workspace.id, id);
      return null;
    });
  }

  function onMark(supplierId: string) {
    if (!workspace) return;
    run(async () => t.chaseMarked((await markRequested(workspace.id, supplierId)).marked));
  }

  async function onCopy(s: ChaseSupplier) {
    try {
      await navigator.clipboard.writeText(`${t.chaseSubject}: ${s.subject}\n\n${s.body}`);
      setNotice(t.chaseCopied);
    } catch {
      setNotice(t.chaseCopyFailed);
    }
  }

  const header = (
    <PageHeader
      title={t.checklistTitle}
      lead={t.checklistIntro}
      actions={
        list && !adding ? (
          <button type="button" onClick={() => setAdding(true)}>
            {t.checklistAddTitle}
          </button>
        ) : undefined
      }
    />
  );
  const page = (body: React.ReactNode) => (
    <div className="stack">
      <div>{header}</div>
      {body}
    </div>
  );
  if (wsError || (error && !list)) return page(<p className="alert">{t.importErrorPrefix} {wsError ?? error}</p>);
  if (workspace === null) return page(<p className="alert">{t.importNoWorkspace}</p>);
  if (!list) return page(<p className="muted">{t.checklistLoading}</p>);

  const listSuppliersShown = [...new Map(list.items.map((i) => [i.supplier_id, i])).values()];
  const rows = supplierFilter ? list.items.filter((i) => i.supplier_id === supplierFilter) : list.items;
  // The counters follow the filter: with one supplier chosen, they count its documents only.
  const counts = supplierFilter
    ? Object.fromEntries(STATUSES.map((st) => [st, rows.filter((i) => i.status === st).length]))
    : list.counts;
  const chaseShown = supplierFilter ? chase.filter((c) => c.supplier_id === supplierFilter) : chase;
  // Name of the filtered supplier: from the checklist rows, else from the supplier list.
  const filterItem = list.items.find((i) => i.supplier_id === supplierFilter);
  const filterSupplier = suppliers.find((x) => x.id === supplierFilter);
  const filterName = filterItem
    ? `${filterItem.supplier_code} · ${filterItem.supplier_name}`
    : filterSupplier
      ? `${filterSupplier.supplier_code} · ${filterSupplier.legal_name}`
      : null;

  return page(
    <>
      <section className="stats stats-5" aria-label={t.checklistTitle}>
        {STATUSES.map((s) => (
          <div key={s} className={`stat stat-${counts[s] ? STATUS_TONE[s] : "idle"}`}>
            <div className="stat-value">{counts[s]}</div>
            <div className="stat-label">{t.checklistStatus[s]}</div>
          </div>
        ))}
      </section>

      {supplierFilter && (
        <div className="filter-banner" role="status">
          <span>
            {rows.length === 0 && filterName
              ? t.checklistNoneForSupplier(filterName)
              : t.checklistOnlySupplier(filterName ?? supplierFilter)}
          </span>
          <button type="button" className="secondary small-btn" onClick={() => filterBySupplier("")}>
            {t.checklistShowAll}
          </button>
        </div>
      )}

      {error && <p className="alert" role="alert">{t.importErrorPrefix} {error}</p>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {adding && (
      <form className="card" onSubmit={onAdd}>
        <h2>{t.checklistAddTitle}</h2>
        <p className="muted compact">{t.checklistAddHint}</p>
        <div className="form-row">
        <label className="field">
          <span>{t.checklistSupplierLabel}</span>
          <select required value={form.supplier} onChange={(e) => setForm({ ...form, supplier: e.target.value })}>
            <option value="">{t.checklistChoose}</option>
            {suppliers.map((s) => (
              <option key={s.id} value={s.id}>{s.supplier_code} · {s.legal_name}</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>{t.checklistProductLabel}</span>
          <select value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value })}>
            <option value="">{t.checklistAllProducts}</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>{p.sku} · {p.name}</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>{t.checklistDocTypeLabel}</span>
          <select value={form.docType} onChange={(e) => setForm({ ...form, docType: e.target.value })}>
            {DOC_TYPES.map((d) => (
              <option key={d} value={d}>{t.docTypes[d]}</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>{t.checklistNoteLabel}</span>
          <input value={form.note} maxLength={500} onChange={(e) => setForm({ ...form, note: e.target.value })} />
        </label>
        </div>
        <div className="actions top">
          <button type="submit" disabled={busy || !form.supplier}>{t.checklistAdd}</button>
          <button type="button" className="secondary" onClick={() => setAdding(false)}>{t.casesCancel}</button>
        </div>
      </form>
      )}

      <section className="card" aria-labelledby="chase-heading">
        <h2 id="chase-heading">{t.chaseTitle}</h2>
        <p className="muted compact">{t.chaseIntro}</p>
        {chaseShown.length === 0 ? (
          <p>{t.chaseEmpty}</p>
        ) : (
          <ul className="chase-list">
            {chaseShown.map((s) => (
              <li key={s.supplier_id} className={`chase ${s.asked_at ? "chase-asked" : ""}`}>
                <div className="chase-head">
                  <strong>{s.supplier_code} · {s.supplier_name}</strong>
                  <span className="muted">
                    {[
                      s.items.length ? t.chaseItems(s.items.length) : null,
                      s.requests.length ? t.chaseQuestions(s.requests.length) : null,
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </span>
                </div>
                <div className="chase-tags">
                  {s.items.map((i) => (
                    <span key={i.id} className={`pill ${STATUS_PILL[i.status]}`}>
                      {t.docTypes[i.doc_type]} · {i.product_sku ?? t.checklistAllProducts} · {t.checklistStatus[i.status]}
                    </span>
                  ))}
                </div>
                {s.requests.length > 0 && (
                  <div className="chase-questions">
                    <p className="compact"><strong>{t.chaseQuestionsTitle}</strong></p>
                    <ul>
                      {s.requests.map((r) => (
                        <li key={r.flag_id}>
                          <span>{r.line.replace(/^- /, "")}</span>
                          <span className="muted chase-question-source">
                            {t.chaseQuestionFrom(r.rule_id)}{" "}
                            <Link href={`/cases/${r.case_id}#flags`}>{r.case_title}</Link>
                            {r.asked_at && ` · ${t.chaseQuestionAsked(day(r.asked_at))}`}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {s.asked_at && <p className="note-inline">{t.chaseAskedOn(day(s.asked_at))}</p>}
                <details>
                  <summary>{t.chaseSubject}: {s.subject}</summary>
                  <textarea
                    className="draft"
                    readOnly
                    aria-label={t.chaseDraftLabel(s.supplier_name)}
                    value={s.body}
                    rows={s.body.split("\n").length + 1}
                  />
                </details>
                <div className="row-actions">
                  <button type="button" onClick={() => onCopy(s)}>{t.chaseCopy}</button>
                  <button type="button" className="secondary" disabled={busy} onClick={() => onMark(s.supplier_id)}>
                    {t.chaseMark}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card" aria-labelledby="checklist-heading">
        <h2 id="checklist-heading">{t.checklistListTitle}</h2>
        {list.items.length > 0 && (
          <div className="list-tools">
            <label className="inline-label">
              <span>{t.checklistColSupplier}</span>
              <select value={supplierFilter} onChange={(e) => filterBySupplier(e.target.value)}>
                <option value="">{t.checklistFilterAll}</option>
                {/* A supplier from the address with nothing on the list yet still shows as chosen. */}
                {supplierFilter && !filterItem && filterName && <option value={supplierFilter}>{filterName}</option>}
                {listSuppliersShown.map((i) => (
                  <option key={i.supplier_id} value={i.supplier_id}>
                    {i.supplier_code} · {i.supplier_name}
                  </option>
                ))}
              </select>
            </label>
            <span className="muted" role="status">{t.checklistShown(rows.length, list.items.length)}</span>
          </div>
        )}
        {list.items.length === 0 ? (
          <p>{t.checklistEmpty}</p>
        ) : (
          <div className="scroll">
            <table className="grid" data-testid="checklist">
              <thead>
                <tr>
                  <th>{t.checklistColStatus}</th>
                  <th>{t.checklistColSupplier}</th>
                  <th>{t.checklistColProduct}</th>
                  <th>{t.checklistColDocument}</th>
                  <th>{t.checklistColValidTo}</th>
                  <th>{t.checklistColOnFile}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {rows.map((i) => (
                  <tr key={i.id} id={`req-${i.id}`} className={i.id === addedId ? "row-new" : undefined}>
                    <td><span className={`pill ${STATUS_PILL[i.status]}`}>{t.checklistStatus[i.status]}</span></td>
                    <td>{i.supplier_code} · {i.supplier_name}</td>
                    <td>{i.product_sku ? `${i.product_sku} · ${i.product_name ?? ""}` : t.checklistAllProducts}</td>
                    <td>
                      {t.docTypes[i.doc_type]}
                      {i.note && <div className="muted small">{i.note}</div>}
                    </td>
                    <td>
                      {i.valid_to ?? "—"}
                      {i.days_left !== null && <div className="muted small">{t.checklistDaysLeft(i.days_left)}</div>}
                      {i.valid_to && !i.valid_to_checked && (
                        <div className="note-inline">{t.checklistDateUnchecked}</div>
                      )}
                    </td>
                    <td>
                      {i.document_id ? <Link href={`/documents/${i.document_id}`}>{i.document_name}</Link> : "—"}
                      {i.last_requested_at && (
                        <div className="muted small">{t.checklistAskedOn(day(i.last_requested_at))}</div>
                      )}
                    </td>
                    <td>
                      <button type="button" className="linklike" disabled={busy} onClick={() => onRemove(i.id)}>
                        {t.checklistRemove}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="note">{t.checklistHowFound(list.due_soon_days)}</p>
      </section>
    </>,
  );
}
