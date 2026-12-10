// All user-facing text lives here, in English (en) and Spanish (es), so the
// product can be translated and renamed in one place. The English object is
// the reference: `Copy` is its type, and the Spanish object must have exactly
// the same keys and function signatures, or `npx tsc --noEmit` fails.

export const APP_NAME = "OriginIQ";

/** What a Today row counts for one case (the same fields as CaseTodo in lib/api.ts). */
type StepCounts = { pending_fields: number; pending_matches: number; unreviewed_flags: number; open_flags: number };

const en = {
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
  languageLabel: "Language",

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
  importIssuesTitle: "Problems and warnings",
  importSeverity: "Type",
  importSeverityLabels: { error: "Error", warning: "Warning" },
  importMessage: "Problem",
  importValue: "Value",
  importCommit: (added: number, changed: number) =>
    changed === 0
      ? `Save ${added} new row${added === 1 ? "" : "s"}`
      : `Save ${added} new and ${changed} changed row${changed === 1 ? "" : "s"}`,
  importCommitting: "Saving…",
  importDone: (created: number, updated: number, unchanged: number, skipped: number) =>
    `Saved ${created} new row${created === 1 ? "" : "s"} and updated ${updated}. ${unchanged} unchanged, ${skipped} skipped with errors.`,
  importAnother: "Import another file",
  importErrorPrefix: "Could not complete this step:",
  // Excel round trip (D-044)
  importRoundTripHint:
    "Fixed something in your Excel? Upload the same file again: OriginIQ shows what changes before saving, and an empty cell never erases saved data.",
  importNew: "New rows",
  importUpdated: "Rows that change saved data",
  importUnchanged: "Unchanged rows",
  importChangesTitle: "What changes in your saved data",
  importChangesIntro: "These codes are already saved. Only the values below change.",
  importCode: "Code",
  importBefore: "Saved now",
  importAfter: "In this file",
  importEmpty: "(empty)",
  importNotInFile: (codes: string[]) =>
    `${codes.length} saved code${codes.length === 1 ? " is" : "s are"} not in this file: ${codes.join(", ")}. Nothing is deleted.`,
  importCorrectedTitle: "Your file, corrected",
  importCorrectedText:
    "Download a copy of your own file. Country names are written as country codes and codes in capitals (yellow), errors are marked red and things to check orange, each with a note, and a sheet called \"OriginIQ\" lists everything. Your original file is not changed. Charts and images may not be kept in the copy.",
  importCorrectedButton: "Download corrected file",
  importCorrectedBusy: "Preparing file…",
  importCorrectedSuffix: "corrected",
  importFieldLabels: {
    supplier_code: "Supplier code",
    legal_name: "Legal name",
    hq_country: "HQ country",
    role: "Role",
    vat_number: "VAT number",
    duns: "DUNS",
    aliases: "Other names (; separated)",
    address_line: "Registered address",
    city: "City",
    ship_from_country: "Ships from (country)",
    sku: "SKU",
    name: "Product name",
    description: "Description",
    mpn: "Manufacturer part number",
    gtin: "GTIN / EAN",
    hs_code_declared: "HS code (declared)",
    origin_country_recorded: "Country of origin (as recorded)",
    relation: "Supplier relation",
  } as Record<string, string>,

  // Documents screen
  documentsTitle: "Documents",
  docUploadAnother: "Upload another document",
  docAllChecked: "All checked",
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
    manufacturing_country: "Manufacturing site country",
    declared_origin: "Declared origin",
    part_number: "Part number",
    valid_from: "Valid from",
    valid_to: "Valid until",
    bom_line: "BOM line",
    origin_kind: "Origin type",
    preference_agreement: "Preferential agreement",
  } as Record<string, string>,

  // Cases list
  casesTitle: "Investigation cases",
  casesIntro:
    "A case groups the documents about one supplier and product. Analysing a case matches the names and part numbers in its documents to your records and lists every statement about origin, with its source.",
  casesDemoHint: "Load the three demo cases with: uv run python -m app.cli load-demo",
  casesEmpty: "No cases yet.",
  casesSearch: "Search by case, supplier or product",
  casesCount: (shown: number, total: number) => (shown === total ? `${total} cases` : `${shown} of ${total} cases`),
  casesNoMatch: "No case matches this search.",
  casesNoFlags: "None",
  casesCancel: "Cancel",
  caseColTitle: "Case",
  caseColDocs: "Documents",
  caseColPending: "Matches to check",
  caseColFlags: "Open flags",
  caseNewTitle: "New case",
  caseTitleLabel: "Title",
  caseSupplierLabel: "Supplier",
  caseProductLabel: "Product",
  caseNone: "— none —",
  caseCreate: "Create case",
  caseCreating: "Creating…",

  // Case detail
  caseSubject: (supplier: string, product: string) => `Supplier: ${supplier} · Product: ${product}`,
  caseNoSubject: "not set",
  // Case page layout (Stage 8.5 step 6)
  caseTabsLabel: "Case sections",
  caseTabFlags: (n: number) => (n ? `Flags (${n})` : "Flags"),
  caseTabWho: "Who says what",
  caseTabSummary: "Summary",
  caseTabNames: (n: number) => (n ? `Names and fields (${n})` : "Names and fields"),
  caseTabConclusion: "Conclusion",
  caseNextStepTitle: "Next step",
  nextStepActions: {
    add_documents: "Attach a document",
    review_fields: "Check names and fields",
    analyse: "Analyse case",
    review_flags: "Review the flags",
    report: "Open report",
  } as Record<string, string>,
  caseGlanceTitle: "Case at a glance",
  caseAnalyzeAgain: "Analyse again",
  whoQuestion: "Question",
  whoResult: "Result",
  whoYourRecords: "Your records",
  whoNotStated: "not stated",
  whoConflict: "Conflict",
  whoResults: { conflict: "Conflict", agree: "Agree", one: "One source", none: "No source" },
  flagSaved: (word: string) => `Saved: ${word}.`,
  flagCurrent: (word: string, who: string, when: string) => `Current decision: ${word} (${who}, ${when}).`,
  flagReplaceConfirm: (now: string, next: string) =>
    `This flag is already marked "${now}". Replace it with "${next}"? Both stay in the audit log.`,
  caseAnalyze: "Analyse case",
  caseAnalyzing: "Analysing…",
  caseAnalyzedAt: (when: string) => `Last analysed ${when}.`,
  caseNeverAnalyzed: "Not analysed yet. Analyse the case after attaching or reviewing documents.",
  caseAnalyzeDone: (claims: number, flags: number, newFlags: number, resolved: number) =>
    `Found ${claims} statement${claims === 1 ? "" : "s"} and ${flags} open flag${flags === 1 ? "" : "s"} (${newFlags} new, ${resolved} resolved since last time).`,
  caseDocsTitle: "Documents in this case",
  caseNoDocs: "No documents attached.",
  caseAttachLabel: "Attach a document",
  caseAttachPick: "— choose a document —",
  caseAttach: "Attach",
  caseDetach: "Detach",
  caseNoFreeDocs: "Every uploaded document already belongs to a case.",

  matchesTitle: "Matches to your records",
  matchesIntro:
    "Only an exact part number or identifier is confirmed automatically. Names and near part numbers wait for your decision.",
  matchesEmpty: "No matches yet. Analyse the case.",
  matchColMention: "In the document",
  matchColRecord: "Your record",
  matchColHow: "How",
  matchColScore: "Score",
  matchColStatus: "Status",
  matchMethods: {
    exact_id: "Exact identifier",
    normalized_name: "Same name (after cleaning)",
    similarity: "Similar",
  } as Record<string, string>,
  matchStatuses: { pending: "To check", confirmed: "Confirmed", rejected: "Rejected" } as Record<string, string>,
  matchConfirm: "Confirm",
  matchReject: "Reject",
  matchBySystem: "automatic",
  matchBy: (who: string) => `by ${who}`,
  unmatchedTitle: "No match found",
  unmatchedIntro: "These names or part numbers match none of your records (or every candidate was rejected).",
  needsReviewTitle: "Fields to review first",
  needsReviewIntro:
    "These values could not be understood, so they are not used. Correct them on the document screen, then analyse again.",
  openInDocument: "review",
  setAsideTitle: "Lines about other products (not used)",
  setAsideIntro:
    "These documents list several part numbers. Only the lines under this case's product are used; the lines below are about other part numbers, so they are left out. If one of them is really this product, confirm its part number in the matches below and analyse again.",
  setAsideFor: (part: string) => `under part number ${part}`,

  pictureIntro:
    "Who says what, side by side. These are statements from documents and your records, not facts: nothing here decides the legal origin.",
  pictureEmpty: "No statements yet. Analyse the case.",
  pictureBy: (who: string, when: string | null) => (when ? `${who}, ${when}` : who),
  claimLabels: {
    hq_country: "Head office",
    operating_country: "Operating site",
    ship_from_country: "Ship-from",
    manufacturing_country: "Manufacturing site",
    declared_origin: "Declared origin",
    manufacturer: "Manufacturer",
  } as Record<string, string>,

  // Dashboard: dimensions
  dashboardIntro:
    "Five separate views of the evidence. There is deliberately no single score: each view shows what it is based on.",
  dimensionStatus: { good: "OK", warn: "Check", bad: "Problem", unknown: "No data" } as Record<string, string>,
  dimensionLabels: {
    evidence_completeness: "Evidence completeness",
    data_consistency: "Data consistency",
    supplier_identity: "Supplier identity",
    document_freshness: "Document freshness",
    origin_conflict: "Origin statements",
  } as Record<string, string>,
  dimensionLimits: {
    evidence_completeness: "Counts document types present, not whether they are correct.",
    data_consistency: "Based on open flags R002, R004 and R005.",
    supplier_identity: "Based on matches between the documents' seller name and the case supplier.",
    document_freshness:
      "Only declarations and certificates of origin are checked. Invoice dates stand in for import dates.",
    origin_conflict: "Document statements only; your own records are shown separately.",
  } as Record<string, string>,
  evidenceTypes: {
    origin_document: "declaration or certificate",
    invoice: "invoice",
    tech_sheet: "technical sheet",
    bom: "bill of materials",
    manufacturer: "manufacturer named",
  } as Record<string, string>,
  dimPresent: (items: string) => `Have: ${items}`,
  dimMissing: (items: string) => `Missing: ${items}`,
  dimNothing: "none",
  dimConsistency: (n: number, rules: string) =>
    n === 0 ? "No open conflict flags." : `${n} open conflict flag${n === 1 ? "" : "s"} (${rules}).`,
  identityLevels: {
    person: "Seller name confirmed by a person.",
    exact: "Matched by an exact identifier.",
    candidate: "Only possible matches so far: confirm one below.",
    unresolved: "The documents' seller does not match the case supplier.",
    no_supplier: "No supplier set for this case.",
  } as Record<string, string>,
  freshnessStates: {
    current: "current",
    not_covering: "does not cover an invoice date",
    expired: "expired",
    stale: "too old",
    undated: "no date",
  } as Record<string, string>,
  dimFreshDoc: (file: string, state: string, date: string | null) =>
    `${file}: ${state}${date ? ` (dated ${date})` : ""}`,
  dimNoOriginDocs: "No declaration or certificate in the case.",
  dimDeclared: (value: string, n: number) => `${value} in ${n} document${n === 1 ? "" : "s"}`,
  dimNoDeclared: "No document declares an origin.",
  dimRecorded: (value: string) => `Your records say ${value}.`,
  dimDeclaredPreferential: (value: string, n: number) =>
    `${value} as preferential origin in ${n} document${n === 1 ? "" : "s"}`,

  // Dashboard: flags
  flagsTitle: "Flags",
  flagsIntro:
    "What the rules found. A flag is a reason to look closer, not a conclusion. Open one to see the rule, the values it used and the evidence.",
  flagsNone: "No open flags.",
  flagsNotRun: "Analyse the case to run the rules.",
  flagsResolvedTitle: (n: number) => `Resolved (${n})`,
  flagResolvedWhy: "Why it was resolved",
  flagResolvedReasons: {
    data_changed: "The data changed: a value was corrected or updated.",
    document_removed: "A document in its evidence was removed from the case.",
    rule_disabled: "The rule was switched off. The problem may still be there.",
    rule_changed: "The rule's logic changed (new version).",
    unknown: "Not recorded (resolved before reasons were kept).",
  } as Record<string, string>,
  severities: { high: "High", medium: "Medium", low: "Low", info: "Info" } as Record<string, string>,
  flagReviewStatuses: {
    unreviewed: "Not reviewed",
    accepted: "Accepted",
    dismissed: "Dismissed",
    needs_info: "Needs info",
  } as Record<string, string>,
  flagRule: (id: string, version: string, name: string) => `${id} v${version} · ${name}`,
  flagWhenFires: "Fires when",
  flagWhy: "Why it fired",
  flagInputs: "Values the rule used",
  flagEvidence: "Evidence",
  flagAction: "Suggested action",
  flagOpenSource: "open",
  flagUnconfirmedTag: "Unconfirmed reading",
  flagUnconfirmedTitle: "This flag depends on a reading nobody has confirmed yet",
  flagUnconfirmedIntro: "Check it in the document before relying on this flag. If the reading is wrong, correct it and analyse the case again.",
  flagUnconfirmedItem: (raw: string, field: string, readAs: string, confidence: string, where: string) =>
    `“${raw}” (${field}) was read as ${readAs}, confidence ${confidence} · ${where}`,
  flagUnconfirmedNotUnderstood: "not understood",
  flagUnconfirmedCheck: "check this reading",
  flagDecisionTitle: "Your decision",
  flagNoteLabel: "Note (required to dismiss)",
  flagAccept: "Accept",
  flagDismiss: "Dismiss",
  flagNeedsInfo: "Needs info",
  flagHistory: "History",
  flagDecisionLine: (decision: string, who: string, when: string, note: string | null) =>
    `${decision} by ${who}, ${when}${note ? `: “${note}”` : ""}`,
  flagDecisionWords: { accept: "Accepted", dismiss: "Dismissed", needs_info: "Needs info" } as Record<string, string>,
  flagReopenedLine: (when: string) =>
    `Reopened by the system, ${when}: the values changed since the last decision. Review it again.`,
  flagValuesThen: "Values then",

  // Analyst's conclusion (D-047)
  conclusionTitle: "Analyst's conclusion",
  conclusionIntro:
    "Your conclusion on this product's origin, with the evidence it rests on. You decide; OriginIQ only records it. A new conclusion replaces the shown one; earlier ones stay in the history.",
  conclusionNone: "No conclusion recorded yet.",
  conclusionNotRun: "Analyse the case first: the evidence to choose from comes from the analysis.",
  conclusionByPerson: (who: string, when: string) =>
    `Recorded by ${who}, ${when}. This is a person's conclusion; OriginIQ did not determine it.`,
  conclusionCountry: "Country of origin",
  conclusionCountryHint: "ISO code or country name, e.g. DE or Germany",
  conclusionKind: "Kind of origin",
  originKinds: {
    non_preferential: "Non-preferential",
    preferential: "Preferential",
    not_stated: "kind not stated",
  } as Record<string, string>,
  pictureKindsNote:
    "Preferential origin (under a trade agreement) and non-preferential origin (where the goods are made) are different questions: only statements of the same kind are compared.",
  conclusionFramework: "Agreement (required for preferential)",
  conclusionFrameworkHint: "e.g. EU-Japan EPA",
  conclusionJurisdiction: "Jurisdiction",
  conclusionValidUntil: "Valid until (optional)",
  conclusionNoEnd: "no end date",
  conclusionExpired: "Expired: review it again.",
  conclusionNote: "Note",
  conclusionEvidence: "Evidence it rests on (choose at least one)",
  conclusionEvidenceTitle: "Evidence it rests on",
  conclusionGone: "no longer in the case after a later analysis",
  conclusionOpenHigh: (flags: string) => `High-severity flags open when it was recorded: ${flags}`,
  conclusionNoteNeededHigh: "A note is required: high-severity flags are still open.",
  conclusionNoteNeededCountry: (country: string) =>
    `A note is required: none of the chosen evidence states ${country}.`,
  conclusionRecord: "Record conclusion",
  conclusionRecordNew: "Record a new conclusion",
  conclusionSaving: "Saving…",
  conclusionSaved: "Conclusion recorded.",
  conclusionEarlier: (n: number) => `Earlier conclusions (${n})`,
  conclusionEarlierLine: (country: string, kind: string, who: string, when: string) =>
    `${country} (${kind}) by ${who}, ${when}`,

  // Narrative (Stage 6)
  narrativeTitle: "Case summary",
  narrativeIntro:
    "A short written summary of the evidence. Every sentence cites the evidence it comes from (EV = a statement from a source, FL = a flag, RS = the rules run). It rewords findings; it does not add any.",
  narrativeGenerate: "Write summary",
  narrativeRegenerate: "Write again",
  narrativeGenerating: "Writing…",
  narrativeNone: "No summary yet.",
  narrativeNotAnalyzed: "Analyse the case first, so the summary has evidence to cite.",
  narrativeWillUse: (provider: string, available: boolean) =>
    available ? `Next summary: AI model (${provider}), checked against the evidence.` : "Next summary: fixed template (no AI configured).",
  narrativeByTemplate: "Written without AI (fixed template)",
  narrativeByLlm: (provider: string, model: string | null) => `Written by AI: ${provider}${model ? ` · ${model}` : ""}, checked against the evidence`,
  narrativeFallback: "Why the template was used",
  narrativeGaps: "Not enough evidence for",
  narrativeEvidenceTitle: "Cited evidence",
  narrativeMeta: (when: string, who: string, prompt: string, attempts: number) =>
    `${when} · ${who} · ${prompt} · ${attempts} AI call${attempts === 1 ? "" : "s"}`,
  narrativeOpen: "open",
  narrativeGoToFlag: "see flag",
  narrativeStale: "Written before the latest analysis: write it again to include changes.",

  // Sign-in (Stage 8)
  signInTitle: "Sign in",
  signInIntro:
    "This demo is shared with a single access code. Ask the owner for it. All data inside is fictional.",
  signInCodeLabel: "Access code",
  signInButton: "Sign in",
  signInBusy: "Signing in…",
  signInChecking: "Checking sign-in…",
  signInExpired: "Your session ended. Please sign in again.",
  signInUnreachable: "The server cannot be reached right now. It may be waking up; try again in a minute.",
  signOut: "Sign out",

  // Report + demo reset (Stage 7)
  reportOpen: "Open report",
  reportDownload: "Download report (HTML)",
  reportHint: "A printable page with the summary, statements, evidence, gaps, flags and sources. Use the browser's Print → Save as PDF for a PDF.",
  resetTitle: "Demo data",
  resetIntro:
    "Reload the three ready-made cases with their known flags. This deletes every case, document, import and decision in the demo workspace (the audit log is kept).",
  resetButton: "Reset demo data",
  resetBusy: "Resetting…",
  resetConfirm: "Reset the demo workspace? All cases, documents, imports and decisions in it will be deleted and reloaded.",
  resetDone: (cases: number, documents: number, flags: number) =>
    `Done: ${cases} cases, ${documents} documents, ${flags} open flags after analysis.`,

  // Navigation bar (every page)
  navLabel: "Main menu",
  navToday: "Today",
  navCases: "Cases",
  navDocuments: "Documents",
  navImport: "Import data",
  navChecklist: "Checklist",
  navGuide: "How it works",
  navGroupWork: "Work",
  navGroupData: "Data",
  navGroupHelp: "Help",
  navMenu: "Menu",
  breadcrumbLabel: "You are here",
  docOpenCase: "Part of a case: open the case →",

  // "Today" home screen
  // Home welcome block (Stage 8.5 step 4)
  welcomeTitle: "Check where purchased parts are really made",
  welcomeLead:
    "OriginIQ helps a trade-compliance analyst investigate the country of origin of parts bought from suppliers. It puts the supplier's documents next to your own records, so you can see what agrees, what conflicts and what is missing.",
  welcomePoints: [
    { title: "Reads the documents.", body: "Certificates, declarations, invoices and parts lists, with the page and line each value came from." },
    { title: "Finds conflicts.", body: "Fixed rules compare every source and flag what disagrees, always with the rule and the evidence." },
    { title: "You decide.", body: "You review each flag. Only a person can set the origin; every decision goes into the audit log and the report." },
  ],
  welcomeFor: "Made for supply-chain and trade-compliance analysts. It supports a decision; it does not give legal advice.",
  welcomeOpenDemo: "Open the demo case",
  welcomeOpenDemoHint: "A part bought through a trader, with conflicting origins.",
  welcomeNoDemoHint: "The demo cases are not loaded: pick a case from the list.",
  welcomeGuide: "How it works",
  welcomeHide: "Hide this introduction",
  welcomeShow: "What is OriginIQ?",
  todayTitle: "Today",
  todayIntro: "What needs your attention. Work from the top down: each case shows the one thing to do next.",
  todayLoading: "Loading your work list…",
  todayStatCases: "Cases needing work",
  todayStatFlags: "Open flags",
  todayStatFields: "Document fields to check",
  todayStatMaster: "Suppliers / products on file",
  todayWorkList: "Your work list",
  todayWorkListEmpty: "No cases yet. Create one in Cases once your documents are uploaded.",
  todayAllDone: "Nothing waiting. Every case is ready for its report.",
  todayOpen: "Open",
  todayFlagsShort: (n: number) => `${n} open flag${n === 1 ? "" : "s"}`,
  todayDocsTitle: "Documents waiting for a check",
  todayDocsEmpty: "All document fields have been checked.",
  todayDocFields: (n: number) => `${n} field${n === 1 ? "" : "s"} to check`,
  nextStepLabels: {
    add_documents: "Add documents",
    review_fields: "Check fields and name matches",
    analyse: "Run the analysis",
    review_flags: "Review the flags",
    report: "Ready: export the report",
  },
  nextStepHints: {
    add_documents: "Attach the supplier's PDFs to this case.",
    review_fields: "Confirm or correct what was read from the PDFs, and which supplier or product they mean.",
    analyse: "Click Analyse on the case: the rules compare all sources.",
    review_flags: "Accept, dismiss with a note, or ask the supplier for more information.",
    report: "Read the summary and download the report for the audit file.",
  },
  todayFlowTitle: "How the work flows",
  todayFlow: [
    { href: "/imports", title: "1. Import data", body: "Supplier and product lists from your company system (Excel or CSV)." },
    { href: "/documents", title: "2. Upload documents", body: "The supplier's PDFs: certificates, declarations, invoices, parts lists." },
    { href: "/cases", title: "3. Investigate a case", body: "One supplier + one product. Analyse, then review each flag." },
    { href: "/cases", title: "4. Export the report", body: "A printable record of evidence, flags and decisions." },
  ],
  todayGuideLink: "New here? Read how a normal day works →",
  todaySystem: "System status and demo tools",
  // Today layout (Stage 8.5 step 6)
  todayToDo: (n: number) => `To do (${n})`,
  todayReady: (n: number) => `Ready for the file (${n})`,
  todayReadyHint: "Nothing waits on these cases: read the summary and download the report.",
  todayStepDetail: (step: string, c: StepCounts): string => {
    const s = (n: number) => (n === 1 ? "" : "s");
    if (step === "add_documents") return "No documents attached yet.";
    if (step === "review_fields") {
      const parts = [];
      if (c.pending_fields) parts.push(`${c.pending_fields} field${s(c.pending_fields)}`);
      if (c.pending_matches) parts.push(`${c.pending_matches} name match${c.pending_matches === 1 ? "" : "es"}`);
      return `${parts.join(" and ")} to check.`;
    }
    if (step === "analyse") return "Documents checked; the rules have not run yet.";
    if (step === "review_flags")
      return `${c.unreviewed_flags} of ${c.open_flags} open flag${s(c.open_flags)} without a decision.`;
    return c.open_flags ? `Every open flag has a decision.` : "No open flags.";
  },
  todayDocsByCase: "Fields to check, grouped by case. Open a file to confirm what was read from it.",
  todayNoCase: "Not in a case",
  todayDocFieldsShort: (n: number) => `${n} field${n === 1 ? "" : "s"}`,

  // Document checklist + chase list (Stage 9.1-9.2)
  checklistTitle: "Supplier document checklist",
  checklistIntro:
    "The documents you need from each supplier, and which ones are missing, expired or about to expire. You decide what is required; OriginIQ checks what is on file.",
  checklistLoading: "Loading the checklist…",
  checklistStatus: {
    expired: "Expired",
    missing: "Missing",
    due_soon: "Expires soon",
    no_end_date: "No end date",
    ok: "OK",
  },
  checklistDaysLeft: (n: number) =>
    n < 0 ? `expired ${-n} day${n === -1 ? "" : "s"} ago` : n === 0 ? "last day today" : `${n} day${n === 1 ? "" : "s"} left`,
  checklistListTitle: "Everything on the list",
  checklistColSupplier: "Supplier",
  checklistColProduct: "Product",
  checklistColDocument: "Document needed",
  checklistColStatus: "Status",
  checklistColValidTo: "Valid until",
  checklistColOnFile: "On file",
  checklistAllProducts: "All products",
  checklistDateUnchecked: "date not checked yet",
  checklistAskedOn: (when: string) => `asked ${when}`,
  checklistRemove: "Remove",
  checklistRemoveConfirm: "Remove this document from the list?",
  checklistEmpty: "Nothing on the list yet. Add the first document you need below.",
  checklistAddTitle: "Add a document you need",
  checklistAddHint: "Leave the product empty when one document covers everything this supplier sends you.",
  checklistSupplierLabel: "Supplier",
  checklistProductLabel: "Product (optional)",
  checklistDocTypeLabel: "Document",
  checklistNoteLabel: "Note (optional)",
  checklistChoose: "Choose…",
  checklistAdd: "Add to the list",
  checklistAdded: (doc: string, supplier: string, status: string) => `Added: ${doc} (${supplier}). Status now: ${status}.`,
  checklistFilterAll: "All suppliers",
  checklistShown: (shown: number, total: number) => (shown === total ? `${total} documents` : `${shown} of ${total} documents`),
  checklistHowFound: (days: number) =>
    `A document counts when it is attached to a case for that supplier (and product). The end date is the "Valid until" line read from the PDF, or your correction of it. "Expires soon" means within ${days} days.`,
  chaseTitle: "Ask suppliers",
  chaseIntro:
    "One ready-made email per supplier with everything missing, expired or expiring soon. Copy it into your own email. OriginIQ never sends anything.",
  chaseEmpty: "Nothing to ask for: every required document is on file and valid.",
  chaseItems: (n: number) => `${n} document${n === 1 ? "" : "s"} to ask for`,
  chaseSubject: "Subject",
  chaseDraftLabel: (supplier: string) => `Email draft for ${supplier}`,
  chaseCopy: "Copy email",
  chaseCopied: "Copied. Paste it into your email.",
  chaseCopyFailed: "Could not copy. Select the text and copy it by hand.",
  chaseMark: "I sent it: mark as asked",
  chaseMarked: (n: number) => `Marked ${n} document${n === 1 ? "" : "s"} as asked today.`,
  chaseAskedOn: (when: string) => `Already asked on ${when}. Wait for the reply, or send it again.`,
  todayChecklistTitle: "Supplier documents",
  todayChecklistEmpty: "No required documents yet. Set up your checklist →",
  todayChecklistLink: "Open the checklist →",

  // "How it works" guide
  guideTitle: "How it works",
  guideIntro:
    "A plain explanation of who uses OriginIQ, where the information comes from, and what a normal working day looks like.",
  guideWhoTitle: "Who uses it",
  guideWho:
    "A trade-compliance or supply-chain analyst at a company that imports goods. Part of the job is to answer one question with proof: where is this product really made? The answer matters for customs duties, trade agreements, sanctions and audits. Today most analysts do this by hand, jumping between spreadsheets, emails and PDFs.",
  guideSourcesTitle: "Where the information comes from",
  guideSources: [
    {
      title: "Lists from the company system (Excel / CSV)",
      body: "Suppliers and products live in the company's ERP (for example SAP, Oracle or Microsoft Dynamics). The analyst exports them as a spreadsheet and uploads it in Import data. OriginIQ checks every row and shows problems before saving. A direct link to the ERP is future work; today you upload the file.",
    },
    {
      title: "Documents from suppliers (PDF)",
      body: "Suppliers send certificates of origin, origin declarations, invoices and parts lists, usually by email or through a supplier portal. The analyst saves the PDF and uploads it in Documents. OriginIQ reads the text and picks out the important fields (country, supplier, part number, dates), each with the exact place on the page.",
    },
  ],
  guideDayTitle: "A normal day, step by step",
  guideDay: [
    { title: "Open Today", body: "The home screen lists what is waiting: cases that need work, the most serious flags first, and documents with fields to check." },
    { title: "Check the supplier paperwork", body: "Checklist shows which required documents are missing, expired or expire soon. For each supplier there is a ready-made email: copy it into your own email, send it, and mark it as asked so you do not ask twice." },
    { title: "New list from the ERP? Import it", body: "Upload the spreadsheet, check that each column is matched to the right field, look at the rows with errors, then save the valid rows." },
    { title: "Supplier sent documents? Upload and check them", body: "Upload the PDF. For each field it found, click to see where it came from on the page, then confirm, correct or reject it. Nothing a person has not checked is treated as fact." },
    { title: "Investigate the case", body: "A case is one supplier + one product. Attach its documents and click Analyse. Nine rules compare the ERP data with the documents and raise flags, for example: the certificate says Germany but the factory is in China, or the certificate has expired." },
    { title: "Decide on each flag", body: "Open each flag to see its evidence. Accept it, dismiss it with a note, or mark that you need more information (then you write to the supplier). Every decision is saved with your name and time." },
    { title: "Close the file", body: "Read the case summary (every sentence points to its evidence) and download the report. That report is what you keep for customs or an audit." },
  ],
  guideExampleTitle: "Example",
  guideExample:
    "A customs broker asks: \"Where is part PRD-2002 made?\" The ERP says Ireland. The supplier's declaration says Germany. The parts list shows the main component comes from China. Instead of building a spreadsheet by hand, the analyst opens the case, clicks Analyse, and sees three flags side by side with the exact lines of each document. They ask the supplier for a new declaration and record the decision.",
  guideNotTitle: "What OriginIQ does not do",
  guideNot: [
    "It never decides the legal country of origin. Only a person can, after reviewing the evidence.",
    "It does not classify goods (HS codes) or give legal advice.",
    "It does not connect to the ERP or to email yet: you upload the files.",
    "Scanned PDFs without text cannot be read yet (no OCR).",
  ],
  guideWordsTitle: "Words you will see",
  guideWords: [
    { term: "Case", meaning: "One investigation: one supplier and one product, with its documents." },
    { term: "Master data", meaning: "The supplier and product lists from the company system." },
    { term: "Flag", meaning: "Something a rule found that looks wrong or missing. It always shows its evidence." },
    { term: "Evidence", meaning: "The exact source of a fact: a spreadsheet row, or a page and line of a PDF." },
    { term: "Certificate of origin", meaning: "A document that states the country where goods were made." },
    { term: "HS code", meaning: "The international customs code for a type of product." },
  ],
  guideStart: "Start with Today →",
};

export type Copy = typeof en;

// Spanish. Same keys and function signatures as `en` (checked by TypeScript).
// Rule ids (R001…), evidence ids (EV, FL, RS) and country codes stay as they are.
const es: Copy = {
  appName: APP_NAME,
  tagline: "Investigación de origen basada en pruebas para analistas de cadena de suministro y cumplimiento aduanero.",
  demoBanner: "Datos de demo: todas las empresas, productos y documentos son ficticios.",
  disclaimer:
    "OriginIQ apoya la revisión humana. No determina legalmente el país de origen, no clasifica mercancías y no da asesoría legal.",
  systemStatus: "Estado del sistema",
  backend: "API del backend",
  database: "Base de datos",
  checking: "Comprobando…",
  statusOk: "OK",
  statusDegraded: "Con fallos",
  statusUnreachable: "Sin conexión",
  statusNotConfigured: "Sin configurar",
  retry: "Comprobar de nuevo",
  languageLabel: "Idioma",

  // Import screen
  importTitle: "Importar una hoja de cálculo",
  importIntro:
    "Sube una lista de proveedores o productos (.csv o .xlsx). Revisas qué columna corresponde a cada campo, ves cada problema con su hoja y número de fila, y solo entonces guardas las filas válidas.",
  importKindLabel: "¿Qué contiene el archivo?",
  importKinds: { suppliers: "Proveedores", products: "Productos" },
  importFileLabel: "Archivo (.csv o .xlsx, máx. 5 MB)",
  importUpload: "Subir y leer archivo",
  importUploading: "Leyendo archivo…",
  importDemoHint: "Prueba los archivos de demo en data/demo/: importa primero suppliers.csv y luego products.xlsx.",
  importNoWorkspace:
    "No hay espacio de trabajo. Crea el de demo con: uv run python -m app.cli init-demo",
  importStepMapping: "1. Revisa qué columna va a cada campo",
  importFileSummary: (file: string, sheet: string | null, rows: number) =>
    `${file}${sheet ? ` · hoja "${sheet}"` : ""} · ${rows} filas de datos`,
  importField: "Campo",
  importColumn: "Columna en tu archivo",
  importNotMapped: "— sin asignar —",
  importRequired: "obligatorio",
  importPreview: "Primeras filas tal como se leyeron del archivo",
  importRow: "Fila",
  importValidate: "Validar todas las filas",
  importValidating: "Validando…",
  importStepResults: "2. Resultado de la validación",
  importValid: "Filas válidas",
  importInvalid: "Filas con errores (se omitirán)",
  importWarnings: "Avisos",
  importNoIssues: "No se encontraron problemas.",
  importIssuesTitle: "Problemas y avisos",
  importSeverity: "Tipo",
  importSeverityLabels: { error: "Error", warning: "Aviso" },
  importMessage: "Problema",
  importValue: "Valor",
  importCommit: (added: number, changed: number) =>
    changed === 0
      ? `Guardar ${added} fila${added === 1 ? "" : "s"} nueva${added === 1 ? "" : "s"}`
      : `Guardar ${added} nueva${added === 1 ? "" : "s"} y ${changed} con cambios`,
  importCommitting: "Guardando…",
  importDone: (created: number, updated: number, unchanged: number, skipped: number) =>
    `Filas nuevas guardadas: ${created}. Actualizadas: ${updated}. Sin cambios: ${unchanged}. Omitidas por errores: ${skipped}.`,
  importAnother: "Importar otro archivo",
  importErrorPrefix: "No se pudo completar este paso:",
  // Excel round trip (D-044)
  importRoundTripHint:
    "¿Corregiste algo en tu Excel? Vuelve a subir el mismo archivo: OriginIQ te enseña qué cambia antes de guardar, y una celda vacía nunca borra lo guardado.",
  importNew: "Filas nuevas",
  importUpdated: "Filas que cambian datos guardados",
  importUnchanged: "Filas sin cambios",
  importChangesTitle: "Qué cambia en tus datos guardados",
  importChangesIntro: "Estos códigos ya estaban guardados. Solo cambian los valores de abajo.",
  importCode: "Código",
  importBefore: "Guardado ahora",
  importAfter: "En este archivo",
  importEmpty: "(vacío)",
  importNotInFile: (codes: string[]) =>
    `${codes.length} código${codes.length === 1 ? "" : "s"} guardado${codes.length === 1 ? " no está" : "s no están"} en este archivo: ${codes.join(", ")}. No se borra nada.`,
  importCorrectedTitle: "Tu archivo, corregido",
  importCorrectedText:
    "Descarga una copia de tu propio archivo. Los nombres de país se escriben como código de país y los códigos en mayúsculas (amarillo), los errores se marcan en rojo y lo que hay que revisar en naranja, cada uno con una nota, y una hoja llamada \"OriginIQ\" lo resume todo. Tu archivo original no cambia. Es posible que la copia no conserve gráficos ni imágenes.",
  importCorrectedButton: "Descargar archivo corregido",
  importCorrectedBusy: "Preparando archivo…",
  importCorrectedSuffix: "corregido",
  importFieldLabels: {
    supplier_code: "Código de proveedor",
    legal_name: "Razón social",
    hq_country: "País de la sede",
    role: "Tipo",
    vat_number: "Número de IVA",
    duns: "DUNS",
    aliases: "Otros nombres (separados por ;)",
    address_line: "Dirección registrada",
    city: "Ciudad",
    ship_from_country: "Envía desde (país)",
    sku: "SKU",
    name: "Nombre del producto",
    description: "Descripción",
    mpn: "Número de pieza del fabricante",
    gtin: "GTIN / EAN",
    hs_code_declared: "Código HS (declarado)",
    origin_country_recorded: "País de origen (según tus registros)",
    relation: "Relación con el proveedor",
  } as Record<string, string>,

  // Documents screen
  documentsTitle: "Documentos",
  docUploadAnother: "Subir otro documento",
  docAllChecked: "Todo revisado",
  documentsIntro:
    "Sube un PDF del proveedor (factura, declaración o certificado de origen, lista de materiales). Se lee el texto de cada página y se extraen los campos conocidos, cada uno con su página, el texto exacto del que sale y una puntuación de confianza. Después tú los confirmas o corriges.",
  docFileLabel: "Archivo PDF (máx. 10 MB)",
  docTypeLabel: "Tipo de documento",
  docTypeAuto: "Detectar por el título",
  docUpload: "Subir y leer PDF",
  docUploading: "Leyendo PDF…",
  docDemoHint: "Prueba los PDF de demo en data/demo/documents/ (tres casos, ocho archivos).",
  docListTitle: "Documentos subidos",
  docListEmpty: "Todavía no hay documentos.",
  docColFile: "Archivo",
  docColType: "Tipo",
  docColPages: "Páginas",
  docColFields: "Campos",
  docColToReview: "Por revisar",
  docColUploaded: "Subido",
  docNoText: "No se encontró texto (quizá es un escaneo; todavía no hay OCR)",
  docTypes: {
    invoice: "Factura",
    origin_declaration: "Declaración de origen",
    origin_certificate: "Certificado de origen",
    tech_sheet: "Ficha técnica",
    bom: "Lista de materiales",
    packing_list: "Lista de bultos",
    other: "Otro",
  },
  docTypeDetected: "detectado",
  docTypeChosen: "elegido por el usuario",

  // Review screen
  reviewIntro:
    "Pulsa un campo para ver dónde se encontró. Confirma los valores correctos; corrige o rechaza el resto. La lectura original siempre se guarda, y cada decisión queda en el registro de auditoría.",
  reviewDownload: "Descargar el PDF original",
  pageCount: (n: number) => `${n} página${n === 1 ? "" : "s"}`,
  reviewSummary: (fields: number, pending: number, low: number) =>
    `${fields} campo${fields === 1 ? "" : "s"} · ${pending} sin revisar · ${low} requiere${low === 1 ? "" : "n"} atención`,
  reviewFieldsTitle: "Campos extraídos",
  reviewNoFields: "No se encontraron campos conocidos en este documento.",
  reviewColField: "Campo",
  reviewColFound: "Texto en el documento",
  reviewColValue: "Leído como",
  reviewColConfidence: "Confianza",
  reviewColStatus: "Estado",
  reviewNotUnderstood: "no se entendió",
  reviewPage: (n: number) => `Página ${n}`,
  reviewPageTitle: "Texto de la página",
  reviewPageHint: "Resaltado: dónde se encontró cada campo. Más oscuro: el campo seleccionado.",
  reviewConfirm: "Confirmar",
  reviewCorrect: "Corregir",
  reviewReject: "Rechazar",
  reviewSave: "Guardar",
  reviewCancel: "Cancelar",
  reviewCorrectLabel: (field: string) => `Valor correcto para ${field}`,
  reviewWas: (value: string) => `lectura automática: ${value}`,
  reviewStatuses: {
    pending: "Sin revisar",
    confirmed: "Confirmado",
    corrected: "Corregido",
    rejected: "Rechazado",
  },
  reviewNeedsAttention: "requiere atención",
  fieldLabels: {
    document_number: "Número de documento",
    document_date: "Fecha del documento",
    supplier_name: "Proveedor / vendedor",
    manufacturer_name: "Fabricante",
    ship_from_country: "País de envío",
    manufacturing_country: "País de la planta de fabricación",
    declared_origin: "Origen declarado",
    part_number: "Número de pieza",
    valid_from: "Válido desde",
    valid_to: "Válido hasta",
    bom_line: "Línea de la lista de materiales",
    origin_kind: "Tipo de origen",
    preference_agreement: "Acuerdo preferencial",
  } as Record<string, string>,

  // Cases list
  casesTitle: "Casos de investigación",
  casesIntro:
    "Un caso agrupa los documentos sobre un proveedor y un producto. Al analizar un caso, los nombres y números de pieza de sus documentos se comparan con tus registros y se lista cada declaración sobre el origen, con su fuente.",
  casesDemoHint: "Carga los tres casos de demo con: uv run python -m app.cli load-demo",
  casesEmpty: "Todavía no hay casos.",
  casesSearch: "Buscar por caso, proveedor o producto",
  casesCount: (shown: number, total: number) => (shown === total ? `${total} casos` : `${shown} de ${total} casos`),
  casesNoMatch: "Ningún caso coincide con la búsqueda.",
  casesNoFlags: "Ninguna",
  casesCancel: "Cancelar",
  caseColTitle: "Caso",
  caseColDocs: "Documentos",
  caseColPending: "Coincidencias por revisar",
  caseColFlags: "Alertas abiertas",
  caseNewTitle: "Nuevo caso",
  caseTitleLabel: "Título",
  caseSupplierLabel: "Proveedor",
  caseProductLabel: "Producto",
  caseNone: "— ninguno —",
  caseCreate: "Crear caso",
  caseCreating: "Creando…",

  // Case detail
  caseSubject: (supplier: string, product: string) => `Proveedor: ${supplier} · Producto: ${product}`,
  caseNoSubject: "sin definir",
  // Diseño de la página del caso (Stage 8.5 step 6)
  caseTabsLabel: "Secciones del caso",
  caseTabFlags: (n: number) => (n ? `Alertas (${n})` : "Alertas"),
  caseTabWho: "Quién dice qué",
  caseTabSummary: "Resumen",
  caseTabNames: (n: number) => (n ? `Nombres y campos (${n})` : "Nombres y campos"),
  caseTabConclusion: "Conclusión",
  caseNextStepTitle: "Siguiente paso",
  nextStepActions: {
    add_documents: "Adjuntar un documento",
    review_fields: "Revisar nombres y campos",
    analyse: "Analizar caso",
    review_flags: "Revisar las alertas",
    report: "Abrir informe",
  } as Record<string, string>,
  caseGlanceTitle: "El caso de un vistazo",
  caseAnalyzeAgain: "Analizar de nuevo",
  whoQuestion: "Pregunta",
  whoResult: "Resultado",
  whoYourRecords: "Tus registros",
  whoNotStated: "no lo indica",
  whoConflict: "Contradicción",
  whoResults: { conflict: "Contradicción", agree: "Coinciden", one: "Una fuente", none: "Sin fuente" },
  flagSaved: (word: string) => `Guardado: ${word}.`,
  flagCurrent: (word: string, who: string, when: string) => `Decisión actual: ${word} (${who}, ${when}).`,
  flagReplaceConfirm: (now: string, next: string) =>
    `Esta alerta ya está marcada como "${now}". ¿Cambiarla a "${next}"? Las dos quedan en el registro de auditoría.`,
  caseAnalyze: "Analizar caso",
  caseAnalyzing: "Analizando…",
  caseAnalyzedAt: (when: string) => `Último análisis: ${when}.`,
  caseNeverAnalyzed: "Todavía sin analizar. Analiza el caso después de adjuntar o revisar documentos.",
  caseAnalyzeDone: (claims: number, flags: number, newFlags: number, resolved: number) =>
    `Se encontraron ${claims} declaraci${claims === 1 ? "ón" : "ones"} y ${flags} alerta${flags === 1 ? "" : "s"} abierta${flags === 1 ? "" : "s"} (${newFlags} nueva${newFlags === 1 ? "" : "s"}, ${resolved} resuelta${resolved === 1 ? "" : "s"} desde la última vez).`,
  caseDocsTitle: "Documentos de este caso",
  caseNoDocs: "No hay documentos adjuntos.",
  caseAttachLabel: "Adjuntar un documento",
  caseAttachPick: "— elige un documento —",
  caseAttach: "Adjuntar",
  caseDetach: "Quitar",
  caseNoFreeDocs: "Todos los documentos subidos ya pertenecen a un caso.",

  matchesTitle: "Coincidencias con tus registros",
  matchesIntro:
    "Solo un número de pieza o identificador exacto se confirma automáticamente. Los nombres y los números de pieza parecidos esperan tu decisión.",
  matchesEmpty: "Todavía no hay coincidencias. Analiza el caso.",
  matchColMention: "En el documento",
  matchColRecord: "Tu registro",
  matchColHow: "Cómo",
  matchColScore: "Puntuación",
  matchColStatus: "Estado",
  matchMethods: {
    exact_id: "Identificador exacto",
    normalized_name: "Mismo nombre (tras limpiarlo)",
    similarity: "Parecido",
  } as Record<string, string>,
  matchStatuses: { pending: "Por revisar", confirmed: "Confirmada", rejected: "Rechazada" } as Record<string, string>,
  matchConfirm: "Confirmar",
  matchReject: "Rechazar",
  matchBySystem: "automática",
  matchBy: (who: string) => `por ${who}`,
  unmatchedTitle: "Sin coincidencia",
  unmatchedIntro: "Estos nombres o números de pieza no coinciden con ninguno de tus registros (o se rechazaron todos los candidatos).",
  needsReviewTitle: "Campos para revisar primero",
  needsReviewIntro:
    "Estos valores no se pudieron entender, así que no se usan. Corrígelos en la pantalla del documento y vuelve a analizar.",
  openInDocument: "revisar",
  setAsideTitle: "Líneas de otros productos (no se usan)",
  setAsideIntro:
    "Estos documentos listan varios números de pieza. Solo se usan las líneas bajo el producto de este caso; las de abajo son de otros números de pieza, así que se dejan fuera. Si alguna es en realidad este producto, confirma su número de pieza en las coincidencias de abajo y vuelve a analizar.",
  setAsideFor: (part: string) => `bajo el número de pieza ${part}`,

  pictureIntro:
    "Quién dice qué, lado a lado. Son declaraciones de documentos y de tus registros, no hechos: nada de esto decide el origen legal.",
  pictureEmpty: "Todavía no hay declaraciones. Analiza el caso.",
  pictureBy: (who: string, when: string | null) => (when ? `${who}, ${when}` : who),
  claimLabels: {
    hq_country: "Sede",
    operating_country: "Centro de operaciones",
    ship_from_country: "País de envío",
    manufacturing_country: "Planta de fabricación",
    declared_origin: "Origen declarado",
    manufacturer: "Fabricante",
  } as Record<string, string>,

  // Dashboard: dimensions
  dashboardIntro:
    "Cinco vistas separadas de las pruebas. A propósito no hay una nota única: cada vista muestra en qué se basa.",
  dimensionStatus: { good: "OK", warn: "Revisar", bad: "Problema", unknown: "Sin datos" } as Record<string, string>,
  dimensionLabels: {
    evidence_completeness: "Pruebas completas",
    data_consistency: "Consistencia de datos",
    supplier_identity: "Identidad del proveedor",
    document_freshness: "Vigencia de documentos",
    origin_conflict: "Declaraciones de origen",
  } as Record<string, string>,
  dimensionLimits: {
    evidence_completeness: "Cuenta los tipos de documento presentes, no si son correctos.",
    data_consistency: "Basado en las alertas abiertas R002, R004 y R005.",
    supplier_identity: "Basado en las coincidencias entre el vendedor de los documentos y el proveedor del caso.",
    document_freshness:
      "Solo se revisan declaraciones y certificados de origen. La fecha de la factura se usa en lugar de la fecha de importación.",
    origin_conflict: "Solo declaraciones de documentos; tus propios registros se muestran aparte.",
  } as Record<string, string>,
  evidenceTypes: {
    origin_document: "declaración o certificado",
    invoice: "factura",
    tech_sheet: "ficha técnica",
    bom: "lista de materiales",
    manufacturer: "fabricante indicado",
  } as Record<string, string>,
  dimPresent: (items: string) => `Hay: ${items}`,
  dimMissing: (items: string) => `Falta: ${items}`,
  dimNothing: "nada",
  dimConsistency: (n: number, rules: string) =>
    n === 0 ? "Sin alertas de conflicto abiertas." : `${n} alerta${n === 1 ? "" : "s"} de conflicto abierta${n === 1 ? "" : "s"} (${rules}).`,
  identityLevels: {
    person: "Nombre del vendedor confirmado por una persona.",
    exact: "Coincide por un identificador exacto.",
    candidate: "Por ahora solo hay posibles coincidencias: confirma una abajo.",
    unresolved: "El vendedor de los documentos no coincide con el proveedor del caso.",
    no_supplier: "Este caso no tiene proveedor definido.",
  } as Record<string, string>,
  freshnessStates: {
    current: "vigente",
    not_covering: "no cubre la fecha de una factura",
    expired: "caducado",
    stale: "demasiado antiguo",
    undated: "sin fecha",
  } as Record<string, string>,
  dimFreshDoc: (file: string, state: string, date: string | null) =>
    `${file}: ${state}${date ? ` (fecha ${date})` : ""}`,
  dimNoOriginDocs: "No hay declaración ni certificado en el caso.",
  dimDeclared: (value: string, n: number) => `${value} en ${n} documento${n === 1 ? "" : "s"}`,
  dimNoDeclared: "Ningún documento declara un origen.",
  dimRecorded: (value: string) => `Tus registros dicen ${value}.`,
  dimDeclaredPreferential: (value: string, n: number) =>
    `${value} como origen preferencial en ${n} documento${n === 1 ? "" : "s"}`,

  // Dashboard: flags
  flagsTitle: "Alertas",
  flagsIntro:
    "Lo que encontraron las reglas. Una alerta es un motivo para mirar más de cerca, no una conclusión. Abre una para ver la regla, los valores que usó y las pruebas.",
  flagsNone: "No hay alertas abiertas.",
  flagsNotRun: "Analiza el caso para aplicar las reglas.",
  flagsResolvedTitle: (n: number) => `Resueltas (${n})`,
  flagResolvedWhy: "Por qué se resolvió",
  flagResolvedReasons: {
    data_changed: "Cambiaron los datos: se corrigió o actualizó un valor.",
    document_removed: "Se quitó del caso un documento de sus pruebas.",
    rule_disabled: "Se desactivó la regla. El problema puede seguir ahí.",
    rule_changed: "Cambió la lógica de la regla (nueva versión).",
    unknown: "No registrado (resuelta antes de guardar motivos).",
  } as Record<string, string>,
  severities: { high: "Alta", medium: "Media", low: "Baja", info: "Info" } as Record<string, string>,
  flagReviewStatuses: {
    unreviewed: "Sin revisar",
    accepted: "Aceptada",
    dismissed: "Descartada",
    needs_info: "Falta información",
  } as Record<string, string>,
  flagRule: (id: string, version: string, name: string) => `${id} v${version} · ${name}`,
  flagWhenFires: "Se activa cuando",
  flagWhy: "Por qué se activó",
  flagInputs: "Valores que usó la regla",
  flagEvidence: "Pruebas",
  flagAction: "Acción sugerida",
  flagOpenSource: "abrir",
  flagUnconfirmedTag: "Lectura sin confirmar",
  flagUnconfirmedTitle: "Esta alerta depende de una lectura que nadie ha confirmado todavía",
  flagUnconfirmedIntro: "Compruébela en el documento antes de fiarse de esta alerta. Si la lectura está mal, corríjala y vuelva a analizar el caso.",
  flagUnconfirmedItem: (raw: string, field: string, readAs: string, confidence: string, where: string) =>
    `«${raw}» (${field}) se leyó como ${readAs}, confianza ${confidence} · ${where}`,
  flagUnconfirmedNotUnderstood: "no entendido",
  flagUnconfirmedCheck: "revisar esta lectura",
  flagDecisionTitle: "Tu decisión",
  flagNoteLabel: "Nota (obligatoria para descartar)",
  flagAccept: "Aceptar",
  flagDismiss: "Descartar",
  flagNeedsInfo: "Falta información",
  flagHistory: "Historial",
  flagDecisionLine: (decision: string, who: string, when: string, note: string | null) =>
    `${decision} por ${who}, ${when}${note ? `: “${note}”` : ""}`,
  flagDecisionWords: { accept: "Aceptada", dismiss: "Descartada", needs_info: "Falta información" } as Record<string, string>,
  flagReopenedLine: (when: string) =>
    `Reabierta por el sistema, ${when}: los valores cambiaron desde la última decisión. Revísala de nuevo.`,
  flagValuesThen: "Valores entonces",

  // Conclusión del analista (D-047)
  conclusionTitle: "Conclusión del analista",
  conclusionIntro:
    "Tu conclusión sobre el origen de este producto, con las pruebas en que se basa. Decides tú; OriginIQ solo la registra. Una conclusión nueva sustituye a la mostrada; las anteriores quedan en el historial.",
  conclusionNone: "Aún no hay conclusión.",
  conclusionNotRun: "Analiza el caso primero: las pruebas para elegir salen del análisis.",
  conclusionByPerson: (who: string, when: string) =>
    `Registrada por ${who}, ${when}. Es la conclusión de una persona; OriginIQ no la ha determinado.`,
  conclusionCountry: "País de origen",
  conclusionCountryHint: "Código ISO o nombre del país, p. ej. DE o Alemania",
  conclusionKind: "Tipo de origen",
  originKinds: {
    non_preferential: "No preferencial",
    preferential: "Preferencial",
    not_stated: "tipo no indicado",
  } as Record<string, string>,
  pictureKindsNote:
    "El origen preferencial (con un acuerdo comercial) y el no preferencial (dónde se fabrica) son preguntas distintas: solo se comparan declaraciones del mismo tipo.",
  conclusionFramework: "Acuerdo (obligatorio si es preferencial)",
  conclusionFrameworkHint: "p. ej. AAE UE-Japón",
  conclusionJurisdiction: "Jurisdicción",
  conclusionValidUntil: "Válida hasta (opcional)",
  conclusionNoEnd: "sin fecha de fin",
  conclusionExpired: "Caducada: revísala de nuevo.",
  conclusionNote: "Nota",
  conclusionEvidence: "Pruebas en que se basa (elige al menos una)",
  conclusionEvidenceTitle: "Pruebas en que se basa",
  conclusionGone: "ya no está en el caso tras un análisis posterior",
  conclusionOpenHigh: (flags: string) => `Alertas altas abiertas al registrarla: ${flags}`,
  conclusionNoteNeededHigh: "Hace falta una nota: aún hay alertas altas abiertas.",
  conclusionNoteNeededCountry: (country: string) =>
    `Hace falta una nota: ninguna prueba elegida dice ${country}.`,
  conclusionRecord: "Registrar conclusión",
  conclusionRecordNew: "Registrar una conclusión nueva",
  conclusionSaving: "Guardando…",
  conclusionSaved: "Conclusión registrada.",
  conclusionEarlier: (n: number) => `Conclusiones anteriores (${n})`,
  conclusionEarlierLine: (country: string, kind: string, who: string, when: string) =>
    `${country} (${kind}) por ${who}, ${when}`,

  // Narrative (Stage 6)
  narrativeTitle: "Resumen del caso",
  narrativeIntro:
    "Un resumen breve de las pruebas. Cada frase cita la prueba de la que sale (EV = una declaración de una fuente, FL = una alerta, RS = la ejecución de las reglas). Reformula hallazgos; no añade ninguno.",
  narrativeGenerate: "Escribir resumen",
  narrativeRegenerate: "Escribir de nuevo",
  narrativeGenerating: "Escribiendo…",
  narrativeNone: "Todavía no hay resumen.",
  narrativeNotAnalyzed: "Analiza el caso primero, para que el resumen tenga pruebas que citar.",
  narrativeWillUse: (provider: string, available: boolean) =>
    available
      ? `Próximo resumen: modelo de IA (${provider}), comprobado contra las pruebas.`
      : "Próximo resumen: plantilla fija (no hay IA configurada).",
  narrativeByTemplate: "Escrito sin IA (plantilla fija)",
  narrativeByLlm: (provider: string, model: string | null) =>
    `Escrito por IA: ${provider}${model ? ` · ${model}` : ""}, comprobado contra las pruebas`,
  narrativeFallback: "Por qué se usó la plantilla",
  narrativeGaps: "No hay pruebas suficientes para",
  narrativeEvidenceTitle: "Pruebas citadas",
  narrativeMeta: (when: string, who: string, prompt: string, attempts: number) =>
    `${when} · ${who} · ${prompt} · ${attempts} llamada${attempts === 1 ? "" : "s"} a la IA`,
  narrativeOpen: "abrir",
  narrativeGoToFlag: "ver alerta",
  narrativeStale: "Escrito antes del último análisis: vuelve a escribirlo para incluir los cambios.",

  // Sign-in (Stage 8)
  signInTitle: "Iniciar sesión",
  signInIntro:
    "Esta demo se comparte con un único código de acceso. Pídeselo al propietario. Todos los datos son ficticios.",
  signInCodeLabel: "Código de acceso",
  signInButton: "Entrar",
  signInBusy: "Entrando…",
  signInChecking: "Comprobando la sesión…",
  signInExpired: "Tu sesión terminó. Vuelve a iniciar sesión.",
  signInUnreachable: "No se puede conectar con el servidor ahora mismo. Puede que se esté despertando; inténtalo de nuevo en un minuto.",
  signOut: "Cerrar sesión",

  // Report + demo reset (Stage 7)
  reportOpen: "Abrir informe",
  reportDownload: "Descargar informe (HTML)",
  reportHint:
    "Una página imprimible con el resumen, las declaraciones, las pruebas, los huecos, las alertas y las fuentes. Para un PDF, usa Imprimir → Guardar como PDF en el navegador.",
  resetTitle: "Datos de demo",
  resetIntro:
    "Vuelve a cargar los tres casos preparados con sus alertas conocidas. Borra todos los casos, documentos, importaciones y decisiones del espacio de demo (el registro de auditoría se conserva).",
  resetButton: "Restablecer datos de demo",
  resetBusy: "Restableciendo…",
  resetConfirm:
    "¿Restablecer el espacio de demo? Se borrarán y volverán a cargar todos sus casos, documentos, importaciones y decisiones.",
  resetDone: (cases: number, documents: number, flags: number) =>
    `Hecho: ${cases} casos, ${documents} documentos, ${flags} alertas abiertas tras el análisis.`,

  // Navigation bar (every page)
  navLabel: "Menú principal",
  navToday: "Hoy",
  navCases: "Casos",
  navDocuments: "Documentos",
  navImport: "Importar datos",
  navChecklist: "Control de documentos",
  navGuide: "Cómo funciona",
  navGroupWork: "Trabajo",
  navGroupData: "Datos",
  navGroupHelp: "Ayuda",
  navMenu: "Menú",
  breadcrumbLabel: "Estás aquí",
  docOpenCase: "Forma parte de un caso: abrir el caso →",

  // "Today" home screen
  // Bloque de bienvenida de la página de inicio (Stage 8.5 step 4)
  welcomeTitle: "Comprueba dónde se fabrican de verdad las piezas que compras",
  welcomeLead:
    "OriginIQ ayuda a un analista de cumplimiento aduanero a investigar el país de origen de las piezas compradas a proveedores. Pone los documentos del proveedor junto a tus propios datos, para que veas qué coincide, qué se contradice y qué falta.",
  welcomePoints: [
    { title: "Lee los documentos.", body: "Certificados, declaraciones, facturas y listas de piezas, con la página y la línea de donde sale cada dato." },
    { title: "Encuentra contradicciones.", body: "Reglas fijas comparan todas las fuentes y marcan lo que no coincide, siempre con la regla y la prueba." },
    { title: "Tú decides.", body: "Revisas cada alerta. Solo una persona puede fijar el origen; cada decisión queda en el registro de auditoría y en el informe." },
  ],
  welcomeFor: "Pensado para analistas de cadena de suministro y cumplimiento aduanero. Ayuda a decidir; no es asesoramiento legal.",
  welcomeOpenDemo: "Abrir el caso de demo",
  welcomeOpenDemoHint: "Una pieza comprada a través de un intermediario, con orígenes que se contradicen.",
  welcomeNoDemoHint: "Los casos de demo no están cargados: elige un caso de la lista.",
  welcomeGuide: "Cómo funciona",
  welcomeHide: "Ocultar esta introducción",
  welcomeShow: "¿Qué es OriginIQ?",
  todayTitle: "Hoy",
  todayIntro: "Lo que necesita tu atención. Trabaja de arriba abajo: cada caso muestra lo único que toca hacer ahora.",
  todayLoading: "Cargando tu lista de trabajo…",
  todayStatCases: "Casos con trabajo pendiente",
  todayStatFlags: "Alertas abiertas",
  todayStatFields: "Campos de documentos por revisar",
  todayStatMaster: "Proveedores / productos registrados",
  todayWorkList: "Tu lista de trabajo",
  todayWorkListEmpty: "Aún no hay casos. Crea uno en Casos cuando hayas subido los documentos.",
  todayAllDone: "Nada pendiente. Todos los casos están listos para su informe.",
  todayOpen: "Abrir",
  todayFlagsShort: (n: number) => `${n} alerta${n === 1 ? "" : "s"} abierta${n === 1 ? "" : "s"}`,
  todayDocsTitle: "Documentos pendientes de revisar",
  todayDocsEmpty: "Todos los campos de los documentos están revisados.",
  todayDocFields: (n: number) => `${n} campo${n === 1 ? "" : "s"} por revisar`,
  nextStepLabels: {
    add_documents: "Añadir documentos",
    review_fields: "Revisar campos y coincidencias de nombres",
    analyse: "Ejecutar el análisis",
    review_flags: "Revisar las alertas",
    report: "Listo: exportar el informe",
  },
  nextStepHints: {
    add_documents: "Adjunta a este caso los PDF del proveedor.",
    review_fields: "Confirma o corrige lo leído en los PDF y a qué proveedor o producto se refieren.",
    analyse: "Pulsa Analizar en el caso: las reglas comparan todas las fuentes.",
    review_flags: "Acepta, descarta con una nota o pide más información al proveedor.",
    report: "Lee el resumen y descarga el informe para el archivo de auditoría.",
  },
  todayFlowTitle: "Cómo fluye el trabajo",
  todayFlow: [
    { href: "/imports", title: "1. Importar datos", body: "Listas de proveedores y productos del sistema de la empresa (Excel o CSV)." },
    { href: "/documents", title: "2. Subir documentos", body: "Los PDF del proveedor: certificados, declaraciones, facturas, listas de piezas." },
    { href: "/cases", title: "3. Investigar un caso", body: "Un proveedor + un producto. Analiza y revisa cada alerta." },
    { href: "/cases", title: "4. Exportar el informe", body: "Un registro imprimible de pruebas, alertas y decisiones." },
  ],
  todayGuideLink: "¿Eres nuevo? Lee cómo es un día normal →",
  todaySystem: "Estado del sistema y herramientas de demo",
  todayToDo: (n: number) => `Por hacer (${n})`,
  todayReady: (n: number) => `Listos para el archivo (${n})`,
  todayReadyHint: "Nada espera en estos casos: lee el resumen y descarga el informe.",
  todayStepDetail: (step: string, c: StepCounts): string => {
    const s = (n: number) => (n === 1 ? "" : "s");
    if (step === "add_documents") return "Aún no hay documentos adjuntos.";
    if (step === "review_fields") {
      const parts = [];
      if (c.pending_fields) parts.push(`${c.pending_fields} campo${s(c.pending_fields)}`);
      if (c.pending_matches) parts.push(`${c.pending_matches} coincidencia${s(c.pending_matches)} de nombre`);
      return `${parts.join(" y ")} por revisar.`;
    }
    if (step === "analyse") return "Documentos revisados; las reglas aún no se han ejecutado.";
    if (step === "review_flags")
      return `${c.unreviewed_flags} de ${c.open_flags} alerta${s(c.open_flags)} abierta${s(c.open_flags)} sin decisión.`;
    return c.open_flags ? "Todas las alertas abiertas tienen una decisión." : "Sin alertas abiertas.";
  },
  todayDocsByCase: "Campos por revisar, agrupados por caso. Abre un archivo para confirmar lo que se leyó.",
  todayNoCase: "Sin caso",
  todayDocFieldsShort: (n: number) => `${n} campo${n === 1 ? "" : "s"}`,

  // Lista de documentos + lista de reclamos (Etapa 9.1-9.2)
  checklistTitle: "Control de documentos de proveedores",
  checklistIntro:
    "Los documentos que necesitas de cada proveedor, y cuáles faltan, están vencidos o están por vencer. Tú decides qué se exige; OriginIQ revisa lo que hay en archivo.",
  checklistLoading: "Cargando la lista…",
  checklistStatus: {
    expired: "Vencido",
    missing: "Falta",
    due_soon: "Vence pronto",
    no_end_date: "Sin fecha de fin",
    ok: "OK",
  },
  checklistDaysLeft: (n: number) =>
    n < 0 ? `venció hace ${-n} día${n === -1 ? "" : "s"}` : n === 0 ? "hoy es el último día" : `quedan ${n} día${n === 1 ? "" : "s"}`,
  checklistListTitle: "Todo lo que está en la lista",
  checklistColSupplier: "Proveedor",
  checklistColProduct: "Producto",
  checklistColDocument: "Documento necesario",
  checklistColStatus: "Estado",
  checklistColValidTo: "Válido hasta",
  checklistColOnFile: "En archivo",
  checklistAllProducts: "Todos los productos",
  checklistDateUnchecked: "fecha aún sin revisar",
  checklistAskedOn: (when: string) => `pedido el ${when}`,
  checklistRemove: "Quitar",
  checklistRemoveConfirm: "¿Quitar este documento de la lista?",
  checklistEmpty: "La lista está vacía. Añade abajo el primer documento que necesitas.",
  checklistAddTitle: "Añadir un documento que necesitas",
  checklistAddHint: "Deja el producto vacío si un solo documento cubre todo lo que te envía este proveedor.",
  checklistSupplierLabel: "Proveedor",
  checklistProductLabel: "Producto (opcional)",
  checklistDocTypeLabel: "Documento",
  checklistNoteLabel: "Nota (opcional)",
  checklistChoose: "Elige…",
  checklistAdd: "Añadir a la lista",
  checklistAdded: (doc: string, supplier: string, status: string) => `Añadido: ${doc} (${supplier}). Estado ahora: ${status}.`,
  checklistFilterAll: "Todos los proveedores",
  checklistShown: (shown: number, total: number) => (shown === total ? `${total} documentos` : `${shown} de ${total} documentos`),
  checklistHowFound: (days: number) =>
    `Un documento cuenta cuando está adjunto a un caso de ese proveedor (y producto). La fecha de fin es la línea "Valid until" leída del PDF, o tu corrección. "Vence pronto" significa en ${days} días o menos.`,
  chaseTitle: "Pedir a proveedores",
  chaseIntro:
    "Un correo listo por proveedor con todo lo que falta, está vencido o vence pronto. Cópialo en tu propio correo. OriginIQ nunca envía nada.",
  chaseEmpty: "No hay nada que pedir: todos los documentos exigidos están en archivo y vigentes.",
  chaseItems: (n: number) => `${n} documento${n === 1 ? "" : "s"} por pedir`,
  chaseSubject: "Asunto",
  chaseDraftLabel: (supplier: string) => `Borrador de correo para ${supplier}`,
  chaseCopy: "Copiar correo",
  chaseCopied: "Copiado. Pégalo en tu correo.",
  chaseCopyFailed: "No se pudo copiar. Selecciona el texto y cópialo a mano.",
  chaseMark: "Ya lo envié: marcar como pedido",
  chaseMarked: (n: number) => `${n} documento${n === 1 ? "" : "s"} marcado${n === 1 ? "" : "s"} como pedido${n === 1 ? "" : "s"} hoy.`,
  chaseAskedOn: (when: string) => `Ya se pidió el ${when}. Espera la respuesta o vuelve a enviarlo.`,
  todayChecklistTitle: "Documentos de proveedores",
  todayChecklistEmpty: "Aún no hay documentos exigidos. Prepara tu lista →",
  todayChecklistLink: "Abrir la lista →",

  // "How it works" guide
  guideTitle: "Cómo funciona",
  guideIntro:
    "Una explicación sencilla de quién usa OriginIQ, de dónde sale la información y cómo es un día normal de trabajo.",
  guideWhoTitle: "Quién lo usa",
  guideWho:
    "Un analista de cumplimiento aduanero o de cadena de suministro en una empresa que importa mercancía. Parte de su trabajo es responder una pregunta con pruebas: ¿dónde se fabrica realmente este producto? La respuesta importa para aranceles, acuerdos comerciales, sanciones y auditorías. Hoy casi todos lo hacen a mano, saltando entre hojas de cálculo, correos y PDF.",
  guideSourcesTitle: "De dónde sale la información",
  guideSources: [
    {
      title: "Listas del sistema de la empresa (Excel / CSV)",
      body: "Los proveedores y productos viven en el ERP de la empresa (por ejemplo SAP, Oracle o Microsoft Dynamics). El analista los exporta como hoja de cálculo y la sube en Importar datos. OriginIQ revisa cada fila y muestra los problemas antes de guardar. Una conexión directa con el ERP es trabajo futuro; hoy se sube el archivo.",
    },
    {
      title: "Documentos de los proveedores (PDF)",
      body: "Los proveedores envían certificados de origen, declaraciones de origen, facturas y listas de piezas, normalmente por correo o por un portal de proveedores. El analista guarda el PDF y lo sube en Documentos. OriginIQ lee el texto y extrae los campos importantes (país, proveedor, número de pieza, fechas), cada uno con su lugar exacto en la página.",
    },
  ],
  guideDayTitle: "Un día normal, paso a paso",
  guideDay: [
    { title: "Abre Hoy", body: "La pantalla de inicio lista lo pendiente: casos con trabajo, primero las alertas más graves, y documentos con campos por revisar." },
    { title: "Revisa los papeles de los proveedores", body: "Control de documentos muestra qué documentos exigidos faltan, están vencidos o vencen pronto. Para cada proveedor hay un correo listo: cópialo en tu propio correo, envíalo y márcalo como pedido para no pedirlo dos veces." },
    { title: "¿Lista nueva del ERP? Impórtala", body: "Sube la hoja de cálculo, comprueba que cada columna va al campo correcto, mira las filas con errores y guarda las filas válidas." },
    { title: "¿El proveedor mandó documentos? Súbelos y revísalos", body: "Sube el PDF. En cada campo encontrado, haz clic para ver de dónde salió en la página y confírmalo, corrígelo o recházalo. Nada que una persona no haya revisado se trata como un hecho." },
    { title: "Investiga el caso", body: "Un caso es un proveedor + un producto. Adjunta sus documentos y pulsa Analizar. Nueve reglas comparan los datos del ERP con los documentos y levantan alertas, por ejemplo: el certificado dice Alemania pero la fábrica está en China, o el certificado ha caducado." },
    { title: "Decide sobre cada alerta", body: "Abre cada alerta para ver sus pruebas. Acéptala, descártala con una nota o marca que necesitas más información (y entonces escribes al proveedor). Cada decisión se guarda con tu nombre y la hora." },
    { title: "Cierra el expediente", body: "Lee el resumen del caso (cada frase señala su prueba) y descarga el informe. Ese informe es lo que guardas para aduanas o una auditoría." },
  ],
  guideExampleTitle: "Ejemplo",
  guideExample:
    "Un agente de aduanas pregunta: \"¿Dónde se fabrica la pieza PRD-2002?\" El ERP dice Irlanda. La declaración del proveedor dice Alemania. La lista de piezas muestra que el componente principal viene de China. En lugar de montar una hoja de cálculo a mano, el analista abre el caso, pulsa Analizar y ve tres alertas lado a lado con las líneas exactas de cada documento. Pide al proveedor una declaración nueva y registra la decisión.",
  guideNotTitle: "Lo que OriginIQ no hace",
  guideNot: [
    "Nunca decide el país de origen legal. Solo una persona puede, tras revisar las pruebas.",
    "No clasifica mercancías (códigos HS) ni da asesoría legal.",
    "Aún no se conecta al ERP ni al correo: tú subes los archivos.",
    "Los PDF escaneados sin texto aún no se pueden leer (sin OCR).",
  ],
  guideWordsTitle: "Palabras que verás",
  guideWords: [
    { term: "Caso", meaning: "Una investigación: un proveedor y un producto, con sus documentos." },
    { term: "Datos maestros", meaning: "Las listas de proveedores y productos del sistema de la empresa." },
    { term: "Alerta", meaning: "Algo que una regla encontró que parece incorrecto o falta. Siempre muestra sus pruebas." },
    { term: "Prueba", meaning: "La fuente exacta de un dato: una fila de la hoja, o una página y línea de un PDF." },
    { term: "Certificado de origen", meaning: "Un documento que indica el país donde se fabricó la mercancía." },
    { term: "Código HS", meaning: "El código aduanero internacional para un tipo de producto." },
  ],
  guideStart: "Empieza por Hoy →",
};

export const copy = { en, es } satisfies Record<string, Copy>;

export type Locale = keyof typeof copy;
export const LOCALES: Locale[] = ["en", "es"];
export const DEFAULT_LOCALE: Locale = "en";
