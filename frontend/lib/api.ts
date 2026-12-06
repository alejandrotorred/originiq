// Typed client for the OriginIQ backend API.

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

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store", ...init });
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err = body?.error ?? {};
    throw new ApiError(res.status, err.code ?? `http_${res.status}`, err.message ?? res.statusText, err.details);
  }
  return body as T;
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

export type ValidationSummary = {
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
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
  created_at: string;
  committed_at: string | null;
};

export type CommitResult = { import_id: string; created: number; skipped: number };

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

export function documentFileUrl(workspaceId: string, documentId: string): string {
  return `${API_BASE_URL}/workspaces/${workspaceId}/documents/${documentId}/file`;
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
  review_status: FlagReviewStatus;
  first_seen_at: string;
  last_seen_at: string;
  evidence: FlagEvidence[];
  decisions: { decision: FlagDecision; note: string | null; decided_by: string; decided_at: string }[];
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
};

export type CaseDetail = {
  id: string;
  title: string;
  status: string;
  check_date: string | null;
  jurisdiction: string | null;
  supplier: SupplierSummary | null;
  product: ProductSummary | null;
  documents: DocumentSummary[];
  matches: Match[];
  unmatched: Mention[];
  needs_review: Mention[];
  claims: Claim[];
  flags: Flag[];
  dimensions: Dimension[];
  analyzed_at: string | null;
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

export function listCases(workspaceId: string): Promise<CaseSummary[]> {
  return request(`/workspaces/${workspaceId}/cases`);
}

export function createCase(
  workspaceId: string,
  body: { title: string; supplier_id?: string; product_id?: string },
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

/** The case report is an HTML page served by the backend; open it in a new tab. */
export function caseReportUrl(workspaceId: string, caseId: string, download = false): string {
  const url = `${API_BASE_URL}/workspaces/${workspaceId}/cases/${caseId}/report`;
  return download ? `${url}?download=true` : url;
}

export type ResetResult = { spreadsheets: number; documents: number; cases: number; open_flags: number };

export function resetDemo(workspaceId: string): Promise<ResetResult> {
  return request(`/workspaces/${workspaceId}/demo/reset`, { method: "POST" });
}
