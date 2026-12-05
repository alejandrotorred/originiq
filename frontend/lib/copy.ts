// All user-facing text lives here so the app can be translated (Spanish later)
// and the product renamed in one place.

export const APP_NAME = "OriginIQ";

export const copy = {
  en: {
    appName: APP_NAME,
    tagline: "Evidence-first origin investigation for supply-chain and trade-compliance analysts.",
    demoBanner: "Demo data — all companies, products and documents are fictional.",
    disclaimer:
      "OriginIQ supports human review. It does not make legal country-of-origin determinations, classify goods or give legal advice.",
    systemStatus: "System status",
    backend: "Backend API",
    database: "Database",
    checking: "Checking…",
    statusOk: "OK",
    statusDegraded: "Degraded",
    statusUnreachable: "Unreachable",
    statusNotConfigured: "Not configured",
    retry: "Check again",
    stageNote:
      "Stage 3: documents. Import spreadsheets, upload PDFs and review the fields read from them; matching and cases arrive in later stages.",
    goToImport: "Import a spreadsheet →",
    goToDocuments: "Upload and review documents →",
    backHome: "← Home",

    // Import screen
    importTitle: "Import a spreadsheet",
    importIntro:
      "Upload a supplier or product list (.csv or .xlsx). You check the column mapping, see every row problem with its sheet and row number, and only then save the valid rows.",
    importKindLabel: "What does the file contain?",
    importKinds: { suppliers: "Suppliers", products: "Products" },
    importFileLabel: "File (.csv or .xlsx, max 5 MB)",
    importUpload: "Upload and read file",
    importUploading: "Reading file…",
    importDemoHint: "Try the demo files in data/demo/: import suppliers.csv first, then products.xlsx.",
    importNoWorkspace:
      "No workspace found. Create the demo workspace with: uv run python -m app.cli init-demo",
    importStepMapping: "1. Check the column mapping",
    importFileSummary: (file: string, sheet: string | null, rows: number) =>
      `${file}${sheet ? ` · sheet "${sheet}"` : ""} · ${rows} data rows`,
    importField: "Field",
    importColumn: "Column in your file",
    importNotMapped: "— not mapped —",
    importRequired: "required",
    importPreview: "First rows as read from the file",
    importRow: "Row",
    importValidate: "Validate all rows",
    importValidating: "Validating…",
    importStepResults: "2. Validation results",
    importValid: "Valid rows",
    importInvalid: "Rows with errors (will be skipped)",
    importWarnings: "Warnings",
    importNoIssues: "No problems found.",
    importSeverity: "Type",
    importSeverityLabels: { error: "Error", warning: "Warning" },
    importMessage: "Problem",
    importValue: "Value",
    importCommit: (n: number) => `Save ${n} valid row${n === 1 ? "" : "s"}`,
    importCommitting: "Saving…",
    importDone: (created: number, skipped: number) =>
      `Saved ${created} row${created === 1 ? "" : "s"}. Skipped ${skipped} row${skipped === 1 ? "" : "s"} with errors.`,
    importAnother: "Import another file",
    importErrorPrefix: "Could not complete this step:",

    // Documents screen
    documentsTitle: "Documents",
    documentsIntro:
      "Upload a supplier PDF (invoice, declaration or certificate of origin, BOM). The text of each page is read and known fields are picked out, each with its page, the exact text it came from and a confidence score. You then confirm or correct them.",
    docFileLabel: "PDF file (max 10 MB)",
    docTypeLabel: "Document type",
    docTypeAuto: "Detect from the title",
    docUpload: "Upload and read PDF",
    docUploading: "Reading PDF…",
    docDemoHint: "Try the demo PDFs in data/demo/documents/ (three cases, eight files).",
    docListTitle: "Uploaded documents",
    docListEmpty: "No documents yet.",
    docColFile: "File",
    docColType: "Type",
    docColPages: "Pages",
    docColFields: "Fields",
    docColToReview: "To review",
    docColUploaded: "Uploaded",
    docNoText: "No text found (maybe a scan; OCR is not supported yet)",
    docTypes: {
      invoice: "Invoice",
      origin_declaration: "Declaration of origin",
      origin_certificate: "Certificate of origin",
      tech_sheet: "Technical sheet",
      bom: "Bill of materials",
      packing_list: "Packing list",
      other: "Other",
    },
    docTypeDetected: "detected",
    docTypeChosen: "chosen by user",
    backToDocuments: "← Documents",

    // Review screen
    reviewIntro:
      "Click a field to see where it was found. Confirm values that are right; correct or reject the rest. The original reading is always kept, and every decision is recorded in the audit log.",
    reviewDownload: "Download original PDF",
    pageCount: (n: number) => `${n} page${n === 1 ? "" : "s"}`,
    reviewSummary: (fields: number, pending: number, low: number) =>
      `${fields} fields · ${pending} not reviewed · ${low} need attention`,
    reviewFieldsTitle: "Extracted fields",
    reviewNoFields: "No known fields were found in this document.",
    reviewColField: "Field",
    reviewColFound: "Text in document",
    reviewColValue: "Read as",
    reviewColConfidence: "Confidence",
    reviewColStatus: "Status",
    reviewNotUnderstood: "not understood",
    reviewPage: (n: number) => `Page ${n}`,
    reviewPageTitle: "Page text",
    reviewPageHint: "Highlighted: where each field was found. Darker: the selected field.",
    reviewConfirm: "Confirm",
    reviewCorrect: "Correct",
    reviewReject: "Reject",
    reviewSave: "Save",
    reviewCancel: "Cancel",
    reviewCorrectLabel: (field: string) => `Correct value for ${field}`,
    reviewWas: (value: string) => `machine read: ${value}`,
    reviewStatuses: {
      pending: "Not reviewed",
      confirmed: "Confirmed",
      corrected: "Corrected",
      rejected: "Rejected",
    },
    reviewNeedsAttention: "needs attention",
    fieldLabels: {
      document_number: "Document number",
      document_date: "Document date",
      supplier_name: "Supplier / seller",
      manufacturer_name: "Manufacturer",
      ship_from_country: "Ship-from country",
      declared_origin: "Declared origin",
      part_number: "Part number",
      valid_from: "Valid from",
      valid_to: "Valid until",
      bom_line: "BOM line",
    } as Record<string, string>,
  },
} as const;

export type Locale = keyof typeof copy;
export const t = copy.en;
