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
    stageNote: "Stage 1: project foundation. Case investigation features arrive in later stages.",
  },
} as const;

export type Locale = keyof typeof copy;
export const t = copy.en;
