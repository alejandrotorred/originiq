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
    stageNote: "Stage 2: data foundation. Import supplier and product spreadsheets; documents and cases arrive in later stages.",
    goToImport: "Import a spreadsheet →",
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
  },
} as const;

export type Locale = keyof typeof copy;
export const t = copy.en;
