// Typed client for the OriginIQ backend API.

import { currentLocale } from "./i18n";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

export type DatabaseHealth = {
  status: "ok" | "unavailable" | "not_configured";
  detail: string | null;
};

export type HealthResponse = {
  status: "ok" | "degraded";
  app: string;
  version: string;
  environment: string;
  database: DatabaseHealth;
};

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/health`, { cache: "no-store", signal });
  if (!res.ok) throw new Error(`Health check failed: HTTP ${res.status}`);
  return (await res.json()) as HealthResponse;
}

// ---------------------------------------------------------------- errors

/** Error thrown for any non-2xx response. `message` comes from the API's error shape. */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

// ---------------------------------------------------------------- sign-in (Stage 8, D-032)

// The session token lives in sessionStorage: it is gone when the tab closes, and it is
// sent as an Authorization header (never a cookie), so other sites cannot make the
// browser use it (no CSRF). The trade-off: a script injected into this page could read
// it, which is why the app never renders untrusted HTML.
const TOKEN_KEY = "originiq.session";
export const SIGNED_OUT_EVENT = "originiq:signed-out";

export function getToken(): string | null {
  return typeof window === "undefined" ? null : window.sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) window.sessionStorage.setItem(TOKEN_KEY, token);
  else window.sessionStorage.removeItem(TOKEN_KEY);
}

function authHeaders(init?: RequestInit): Headers {
  const headers = new Headers(init?.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  // Text the backend writes (flag titles, explanations) comes back in this language.
  headers.set("Accept-Language", currentLocale());
  return headers;
}

async function send(path: string, init?: RequestInit): Promise<Response> {
  const res = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store", ...init, headers: authHeaders(init) });
  if (res.status === 401 && !path.startsWith("/auth/")) {
    // The token expired or the secret changed: forget it and show the sign-in form.
    setToken(null);
    window.dispatchEvent(new Event(SIGNED_OUT_EVENT));
  }
  return res;
}

async function failure(res: Response): Promise<ApiError> {
  const body = await res.json().catch(() => null);
  const err = body?.error ?? {};
  return new ApiError(res.status, err.code ?? `http_${res.status}`, err.message ?? res.statusText, err.details);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await send(path, init);
  if (!res.ok) throw await failure(res);
  return (await res.json()) as T;
}

export type SessionState = {
  auth_required: boolean;
  signed_in: boolean;
  token: string | null;
  expires_at: number | null;
};

export function getSessionState(): Promise<SessionState> {
  return request("/auth/session");
}

export async function signIn(code: string): Promise<SessionState> {
  const state = await request<SessionState>("/auth/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
  if (state.token) setToken(state.token);
  return state;
}

// Files (PDFs, reports) need the Authorization header too, so they are fetched here
// and handed to the browser as a blob: URL instead of a plain link.
async function fetchBlob(path: string): Promise<Blob> {
  const res = await send(path);
  if (!res.ok) throw await failure(res);
  return res.blob();
}

function saveBlob(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

/** Open a backend page in a new tab. The tab is opened first (inside the click) so
 * pop-up blockers allow it, then pointed at the downloaded copy. If pop-ups are
 * blocked anyway, the page is saved as a file instead of leaving the app. */
async function openBlobInNewTab(path: string, fallbackName: string): Promise<void> {
  const tab = window.open("", "_blank");
  try {
    const blob = await fetchBlob(path);
    if (!tab) {
      saveBlob(blob, fallbackName);
      return;
    }
    const url = URL.createObjectURL(blob);
    tab.location.href = url;
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (err) {
    tab?.close();
    throw err;
  }
}

// ---------------------------------------------------------------- workspaces + imports

export type Workspace = { id: string; name: string; is_demo: boolean };

export type ImportKind = "suppliers" | "products";

export type FieldSpec = { name: string; label: string; required: boolean };

export type ImportIssue = {
  sheet: string;
  row: number;
  field: string;
  column: string | null;
  severity: "error" | "warning";
  code: string;
  message: string;
  value: unknown;
};

/** One field a re-imported row changes on a saved record (D-044). */
export type RowChange = {
  row: number;
  code: string;
  field: string;
  column: string;
  before: string | null;
  after: string | null;
};

export type ValidationSummary = {
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  /** null on imports checked before re-import existed: then every valid row was new. */
  new_rows: number | null;
  updated_rows: number;
  unchanged_rows: number;
  not_in_file: string[];
  changes: RowChange[];
  error_count: number;
  warning_count: number;
  issues: ImportIssue[];
};

export type ImportBatch = {
  id: string;
  kind: ImportKind;
  status: "uploaded" | "validated" | "committed";
  file_name: string;
  sheet_name: string | null;
  columns: string[];
  fields: FieldSpec[];
  mapping: Record<string, string>;
  row_count: number;
  preview: { row: number; values: Record<string, string | null> }[];
  validation: ValidationSummary | null;
  can_download_corrected: boolean;
  created_at: string;
  committed_at: string | null;
};

export type CommitResult = {
  import_id: string;
  created: number;
  updated: number;
  unchanged: number;
  skipped: number;
};

export function listWorkspaces(): Promise<Workspace[]> {
  return request("/workspaces");
}

export function uploadImport(workspaceId: string, kind: ImportKind, file: File): Promise<ImportBatch> {
  const form = new FormData();
  form.append("file", file);
  form.append("kind", kind);
  return request(`/workspaces/${workspaceId}/imports`, { method: "POST", body: form });
}

export function submitMapping(
  workspaceId: string,
  importId: string,
  mapping: Record<string, string>,
): Promise<ImportBatch> {
  return request(`/workspaces/${workspaceId}/imports/${importId}/mapping`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mapping }),
  });
}

export function commitImport(workspaceId: string, importId: string): Promise<CommitResult> {
  return request(`/workspaces/${workspaceId}/imports/${importId}/commit`, { method: "POST" });
}

/** Save the person's own file, corrected and annotated by OriginIQ (D-044). The name is
 * built here because a cross-origin page cannot read the Content-Disposition header. */
export async function downloadCorrectedFile(
  workspaceId: string,
  importId: string,
  fileName: string,
  suffix: string,
): Promise<void> {
  const blob = await fetchBlob(`/workspaces/${workspaceId}/imports/${importId}/corrected`);
  const stem = fileName.replace(/\.[^.]+$/, "") || "import";
  saveBlob(blob, `${stem}_${suffix}.xlsx`);
}

// ---------------------------------------------------------------- documents

export type DocType =
  | "invoice"
  | "origin_declaration"
  | "origin_certificate"
  | "tech_sheet"
  | "bom"
  | "packing_list"
  | "other";

export type ReviewStatus = "pending" | "confirmed" | "corrected" | "rejected";

export type DocumentSummary = {
  id: string;
  file_name: string;
  doc_type: DocType;
  doc_type_source: "detected" | "user";
  status: "extracted" | "no_text";
  page_count: number;
  size_bytes: number;
  sha256: string;
  created_at: string;
  field_count: number;
  pending_count: number;
  low_confidence_count: number;
  case_id: string | null;
};

export type Extraction = {
  id: string;
  field_name: string;
  raw_value: string;
  normalized_value: string | null;
  corrected_value: string | null;
  value: string | null;
  details: Record<string, unknown> | null;
  page_number: number;
  span_start: number;
  span_end: number;
  method: "rule" | "llm" | "manual";
  extractor: string;
  confidence: string; // decimal sent as a string, e.g. "0.95"
  confidence_reason: string;
  low_confidence: boolean;
  review_status: ReviewStatus;
  review_note: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
};

export type DocumentDetail = DocumentSummary & {
  /** Title of the case it belongs to, for the breadcrumbs; null when not in a case. */
  case_title: string | null;
  extractor_version: string;
  uploaded_by: string;
  pages: { page_number: number; text: string }[];
  extractions: Extraction[];
};

export type ReviewAction = "confirm" | "correct" | "reject";

export function listDocuments(workspaceId: string): Promise<DocumentSummary[]> {
  return request(`/workspaces/${workspaceId}/documents`);
}

export function getDocument(workspaceId: string, documentId: string): Promise<DocumentDetail> {
  return request(`/workspaces/${workspaceId}/documents/${documentId}`);
}

export function uploadDocument(workspaceId: string, file: File, docType?: DocType): Promise<DocumentDetail> {
  const form = new FormData();
  form.append("file", file);
  if (docType) form.append("doc_type", docType);
  return request(`/workspaces/${workspaceId}/documents`, { method: "POST", body: form });
}

export function reviewExtraction(
  workspaceId: string,
  extractionId: string,
  action: ReviewAction,
  value?: string,
): Promise<Extraction> {
  return request(`/workspaces/${workspaceId}/extractions/${extractionId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, value }),
  });
}

export async function downloadDocumentFile(workspaceId: string, documentId: string, fileName: string): Promise<void> {
  saveBlob(await fetchBlob(`/workspaces/${workspaceId}/documents/${documentId}/file`), fileName);
}

// ---------------------------------------------------------------- suppliers + products (for pickers)

export type SupplierSummary = {
  id: string;
  supplier_code: string;
  legal_name: string;
  hq_country: string | null;
  role: string;
};

export type ProductSummary = { id: string; sku: string; name: string; hs_code_declared: string | null };

type Page<T> = { items: T[]; total: number; limit: number; offset: number };

export function listSuppliers(workspaceId: string): Promise<Page<SupplierSummary>> {
  return request(`/workspaces/${workspaceId}/suppliers?limit=200`);
}

export function listProducts(workspaceId: string): Promise<Page<ProductSummary>> {
  return request(`/workspaces/${workspaceId}/products?limit=200`);
}

// ---------------------------------------------------------------- cases, matches, claims

export type CaseSummary = {
  id: string;
  title: string;
  status: string;
  check_date: string | null;
  /** Optional period the case covers, both or neither (D-054). */
  period_start: string | null;
  period_end: string | null;
  /** Set when the case is archived (D-055). */
  archived_at: string | null;
  supplier: SupplierSummary | null;
  product: ProductSummary | null;
  document_count: number;
  pending_matches: number;
  claim_count: number;
  open_flags: number;
  flags_by_severity: Partial<Record<Severity, number>>;
};

export type Severity = "info" | "low" | "medium" | "high";
export type FlagReviewStatus = "unreviewed" | "accepted" | "dismissed" | "needs_info";
export type FlagDecision = "accept" | "dismiss" | "needs_info";

export type FlagEvidence = {
  label: string;
  note: string;
  document_id: string | null;
  extraction_id: string | null;
  page: number | null;
  span_start: number | null;
  span_end: number | null;
  excerpt: string | null;
};

export type Flag = {
  id: string;
  rule_id: string;
  rule_version: string;
  rule_name: string;
  rule_description: string;
  severity: Severity;
  dimension: DimensionKey;
  title: string;
  explanation: string;
  suggested_action: string;
  inputs: Record<string, unknown>;
  document_id: string | null;
  status: "open" | "resolved";
  // Why a resolved flag went away (D-046); null while open or if resolved before reasons were kept.
  resolved_reason: FlagResolvedReason | null;
  // Low-confidence readings nobody has checked that this flag rests on (D-050).
  unconfirmed_readings: UnconfirmedReading[];
  review_status: FlagReviewStatus;
  first_seen_at: string;
  last_seen_at: string;
  evidence: FlagEvidence[];
  decisions: FlagHistoryEntry[];
  /** When the supplier was asked about it, after its latest "needs info" decision (D-057). */
  info_requested_at: string | null;
  info_requested_by: string | null;
};

export type UnconfirmedReading = {
  extraction_id: string;
  document_id: string;
  field: string;
  field_label: string;
  raw_value: string;
  read_as: string | null;
  confidence: string;
  label: string;
};

export type FlagResolvedReason = "data_changed" | "document_removed" | "rule_disabled" | "rule_changed";

// A person's decision, or "reopened": the system sent the flag back because its values
// changed since the last decision (inputs_then = the values that decision was made on).
export type FlagHistoryEntry = {
  decision: FlagDecision | "reopened";
  note: string | null;
  decided_by: string;
  decided_at: string;
  inputs_then: Record<string, unknown> | null;
};

export type DimensionKey =
  | "evidence_completeness"
  | "data_consistency"
  | "supplier_identity"
  | "document_freshness"
  | "origin_conflict";

export type Dimension = {
  key: DimensionKey;
  status: "good" | "warn" | "bad" | "unknown";
  inputs: Record<string, unknown>;
};

export type MatchStatus = "pending" | "confirmed" | "rejected";

export type Match = {
  id: string;
  extraction_id: string;
  document_id: string;
  document_name: string;
  page_number: number;
  mention_field: string;
  mention_text: string;
  entity_type: "supplier" | "product";
  entity: { id: string; code: string; label: string };
  method: "exact_id" | "normalized_name" | "similarity";
  score: string; // decimal as a string, e.g. "0.950"
  features: Record<string, unknown>;
  status: MatchStatus;
  decided_by: string | null;
  decided_at: string | null;
  note: string | null;
};

export type Mention = {
  extraction_id: string;
  document_id: string;
  document_name: string;
  field_name: string;
  raw_value: string;
};

// An origin line about another part number in a multi-product document (D-052).
export type SetAside = Mention & { value: string | null; part_number: string };

export type SourceRef = {
  kind: "document_page" | "spreadsheet_row";
  label: string;
  document_id: string | null;
  page: number | null;
  span_start: number | null;
  span_end: number | null;
  excerpt: string | null;
};

export type Evidence = {
  relation: "supports" | "contradicts";
  related_claim_id: string | null;
  excerpt: string;
  source: SourceRef;
};

export type ClaimType =
  | "hq_country"
  | "operating_country"
  | "ship_from_country"
  | "manufacturing_country"
  | "declared_origin"
  | "manufacturer";

export type Claim = {
  id: string;
  claim_type: ClaimType;
  value: string;
  value_as_printed: string | null;
  asserted_by: string;
  asserted_by_supplier_id: string | null;
  asserted_on: string | null;
  source_kind: "document" | "master_data";
  status: string;
  source: SourceRef;
  evidence: Evidence[];
  // Declared origins only (D-048).
  origin_kind?: "non_preferential" | "preferential" | "not_stated" | null;
  preference_agreement?: string | null;
};

export type CaseDetail = {
  id: string;
  title: string;
  status: string;
  check_date: string | null;
  jurisdiction: string | null;
  period_start: string | null;
  period_end: string | null;
  /** Earliest and latest invoice date in the case: offered, never applied (D-054). */
  suggested_period_start: string | null;
  suggested_period_end: string | null;
  archived_at: string | null;
  archived_by: string | null;
  /** False once anyone has decided something on the case: archive only (D-055). */
  can_delete: boolean;
  supplier: SupplierSummary | null;
  product: ProductSummary | null;
  documents: DocumentSummary[];
  matches: Match[];
  unmatched: Mention[];
  needs_review: Mention[];
  set_aside: SetAside[];
  claims: Claim[];
  flags: Flag[];
  dimensions: Dimension[];
  analyzed_at: string | null;
  conclusions: Conclusion[]; // newest first; the first one is the current one (D-047)
  /** The one thing to do next; same rule as the Today screen. */
  next_step: NextStep;
} & Waiting;

export type OriginKind = "non_preferential" | "preferential";

// The analyst's conclusion: recorded by a person, never set by the system (D-047).
export type Conclusion = {
  id: string;
  country: string;
  origin_kind: OriginKind;
  framework: string | null;
  jurisdiction: string | null;
  valid_until: string | null;
  expired: boolean;
  note: string | null;
  decided_by: string;
  decided_at: string;
  evidence: {
    claim_type: ClaimType;
    value: string;
    value_as_printed: string | null;
    asserted_by: string;
    origin_kind?: string | null;
    preference_agreement?: string | null;
    label: string;
    excerpt: string | null;
    document_id: string | null;
    still_in_case: boolean;
  }[];
  open_high_flags: { rule_id: string; title: string; review_status: string }[];
};

export type ConclusionInput = {
  country: string;
  origin_kind: OriginKind;
  framework?: string;
  claim_ids: string[];
  valid_until?: string;
  note?: string;
};

export type AnalyzeResult = {
  new_candidates: number;
  claims: number;
  evidence: number;
  contradictions: number;
  open_flags: number;
  new_flags: number;
  resolved_flags: number;
  case: CaseDetail;
};

const JSON_HEADERS = { "Content-Type": "application/json" };

export function listCases(workspaceId: string, withArchived = false): Promise<CaseSummary[]> {
  return request(`/workspaces/${workspaceId}/cases${withArchived ? "?archived=true" : ""}`);
}

export function createCase(
  workspaceId: string,
  body: {
    title: string;
    supplier_id?: string;
    product_id?: string;
    period_start?: string;
    period_end?: string;
  },
): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify(body),
  });
}

export function getCase(workspaceId: string, caseId: string): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}`);
}

/** Set, change (both dates) or clear (both null) the case period (D-054). */
export function setCasePeriod(
  workspaceId: string,
  caseId: string,
  period_start: string | null,
  period_end: string | null,
): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/period`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ period_start, period_end }),
  });
}

export function archiveCase(workspaceId: string, caseId: string): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/archive`, { method: "POST" });
}

export function restoreCase(workspaceId: string, caseId: string): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/restore`, { method: "POST" });
}

/** Delete a case nobody has decided anything on; the typed title confirms it (D-055). */
export async function deleteCase(workspaceId: string, caseId: string, confirmTitle: string): Promise<void> {
  const res = await send(`/workspaces/${workspaceId}/cases/${caseId}/delete`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ confirm_title: confirmTitle }),
  });
  if (!res.ok) throw await failure(res);
}

export function attachDocument(workspaceId: string, caseId: string, documentId: string): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/documents`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ document_id: documentId }),
  });
}

export function detachDocument(workspaceId: string, caseId: string, documentId: string): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/documents/${documentId}`, { method: "DELETE" });
}

export function analyzeCase(workspaceId: string, caseId: string): Promise<AnalyzeResult> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/analyze`, { method: "POST" });
}

export function decideMatch(
  workspaceId: string,
  candidateId: string,
  decision: "confirm" | "reject",
  note?: string,
): Promise<Match> {
  return request(`/workspaces/${workspaceId}/match-candidates/${candidateId}/decision`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ decision, note }),
  });
}

export function recordConclusion(
  workspaceId: string,
  caseId: string,
  body: ConclusionInput,
): Promise<CaseDetail> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/conclusion`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify(body),
  });
}

export function decideFlag(
  workspaceId: string,
  flagId: string,
  decision: FlagDecision,
  note?: string,
): Promise<Flag> {
  return request(`/workspaces/${workspaceId}/flags/${flagId}/decision`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ decision, note }),
  });
}

// ---------------------------------------------------------------- narrative (Stage 6)

export type NarrativeStatement = { text: string; citations: string[] };

export type NarrativeEvidence = {
  id: string; // "EV-1", "FL-1", "RS-1"
  kind: "claim" | "flag" | "rules";
  text: string;
  label: string | null;
  document_id: string | null;
  extraction_id: string | null;
  page: number | null;
  flag_id: string | null;
};

export type Narrative = {
  id: string;
  method: "llm" | "template";
  provider: string;
  model: string | null;
  prompt_version: string;
  prompt_hash: string | null;
  attempts: number;
  tokens_in: number | null;
  tokens_out: number | null;
  cost_estimate: string;
  fallback_reason: string | null;
  created_at: string;
  created_by: string;
  statements: NarrativeStatement[];
  insufficient_evidence: string[];
  caveat: string;
  evidence: NarrativeEvidence[];
};

export type NarrativeState = {
  llm_provider: string;
  llm_available: boolean;
  llm_unavailable_reason: string | null;
  narrative: Narrative | null;
};

export function getNarrative(workspaceId: string, caseId: string): Promise<NarrativeState> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/narrative`);
}

export function generateNarrative(workspaceId: string, caseId: string): Promise<NarrativeState> {
  return request(`/workspaces/${workspaceId}/cases/${caseId}/narrative`, { method: "POST" });
}

// ---------------------------------------------------------------- report + demo reset (Stage 7)

/** The case report is an HTML page served by the backend (it carries its own
 * no-script policy, so it stays safe as a blob: URL or a saved file). */
export function openCaseReport(workspaceId: string, caseId: string): Promise<void> {
  return openBlobInNewTab(`/workspaces/${workspaceId}/cases/${caseId}/report`, `case-report-${caseId}.html`);
}

export async function downloadCaseReport(workspaceId: string, caseId: string): Promise<void> {
  const blob = await fetchBlob(`/workspaces/${workspaceId}/cases/${caseId}/report?download=true`);
  saveBlob(blob, `case-report-${caseId}.html`);
}

export type ResetResult = { spreadsheets: number; documents: number; cases: number; open_flags: number };

export function resetDemo(workspaceId: string): Promise<ResetResult> {
  return request(`/workspaces/${workspaceId}/demo/reset`, { method: "POST" });
}

// ---------------------------------------------------------------- overview ("Today" screen)

export type NextStep =
  | "add_documents"
  | "review_fields"
  | "analyse"
  | "review_flags"
  | "waiting_for_info" // every flag decided, but one still needs more information
  | "report";

/** Open flags whose latest decision is "needs more information", and since when. */
export type Waiting = {
  waiting_flags: number;
  waiting_rules: string[];
  waiting_since: string | null; // the oldest "needs info" decision
  waiting_asked_at: string | null; // when the supplier was asked; null until every flag was (D-057)
};

export type CaseTodo = {
  id: string;
  title: string;
  next_step: NextStep;
  open_flags: number;
  unreviewed_flags: number;
  pending_fields: number;
  pending_matches: number;
  top_severity: Severity | null;
  period_start: string | null;
  period_end: string | null;
  supplier_id: string | null;
  supplier_name: string | null; // who a waiting case usually waits for
} & Waiting;

export type DocumentTodo = { id: string; file_name: string; pending_fields: number; case_id: string | null };

export type Overview = {
  suppliers: number;
  products: number;
  imports: number;
  documents: number;
  cases: number;
  open_flags: number;
  flags_by_severity: Partial<Record<Severity, number>>;
  fields_to_review: number;
  cases_todo: CaseTodo[];
  documents_todo: DocumentTodo[];
  checklist: Record<ChecklistStatus, number>;
  /** The demo case the home page offers to open; null when it is not loaded. */
  demo_case_id: string | null;
  /** One real conflict from the demo case for the home intro; null until it is analysed. */
  demo_snapshot?: DemoSnapshot | null;
};

export type DemoSnapshot = {
  case_id: string;
  question: ClaimType;
  sources: {
    document_id: string | null; // null: your own records
    doc_type: string | null;
    file_name: string | null;
    value: string;
    value_as_printed: string | null;
    conflict: boolean;
  }[];
  flag: { id: string; rule_id: string; severity: Severity; title: string } | null;
};

export function getOverview(workspaceId: string): Promise<Overview> {
  return request(`/workspaces/${workspaceId}/overview`);
}

// ---------------------------------------------------------------- checklist + chase list (Stage 9.1-9.2)

export type ChecklistStatus = "expired" | "missing" | "due_soon" | "no_end_date" | "ok";

export type ChecklistItem = {
  id: string;
  supplier_id: string;
  supplier_code: string;
  supplier_name: string;
  product_id: string | null;
  product_sku: string | null;
  product_name: string | null;
  doc_type: DocType;
  note: string | null;
  status: ChecklistStatus;
  document_id: string | null;
  document_name: string | null;
  case_id: string | null;
  valid_to: string | null; // ISO date
  valid_to_checked: boolean;
  days_left: number | null; // negative once expired
  last_requested_at: string | null;
};

export type Checklist = {
  on: string;
  due_soon_days: number;
  counts: Record<ChecklistStatus, number>;
  items: ChecklistItem[];
};

export type ChaseSupplier = {
  supplier_id: string;
  supplier_code: string;
  supplier_name: string;
  items: ChecklistItem[];
  asked_at: string | null;
  subject: string;
  body: string;
  /** Questions from open "needs more information" flags (D-057). */
  requests: InfoRequest[];
};

export type InfoRequest = {
  flag_id: string;
  case_id: string;
  case_title: string;
  rule_id: string;
  line: string; // the email line, in the page language
  asked_at: string | null;
};

export function getChecklist(workspaceId: string): Promise<Checklist> {
  return request(`/workspaces/${workspaceId}/checklist`);
}

export function addRequirement(
  workspaceId: string,
  body: { supplier_id: string; product_id?: string; doc_type: DocType; note?: string },
): Promise<{ id: string }> {
  return request(`/workspaces/${workspaceId}/requirements`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify(body),
  });
}

export async function removeRequirement(workspaceId: string, requirementId: string): Promise<void> {
  const res = await send(`/workspaces/${workspaceId}/requirements/${requirementId}`, { method: "DELETE" });
  if (!res.ok) throw await failure(res);
}

export function getChaseList(workspaceId: string): Promise<{ on: string; suppliers: ChaseSupplier[] }> {
  return request(`/workspaces/${workspaceId}/chase`);
}

export function markRequested(workspaceId: string, supplierId: string): Promise<{ marked: number }> {
  return request(`/workspaces/${workspaceId}/chase/${supplierId}/requested`, { method: "POST" });
}
