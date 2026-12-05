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
