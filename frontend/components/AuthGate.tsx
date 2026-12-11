"use client";

// Shows the sign-in form instead of the page when the backend needs an access code
// and this tab has no valid session token (D-032). When no access code is configured
// (local development) it shows the page straight away.

import { useEffect, useState } from "react";
import { getSessionState, setToken, SIGNED_OUT_EVENT, signIn } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { errorText } from "@/lib/useWorkspace";

type Gate = "checking" | "open" | "signed-in" | "needs-sign-in" | "unreachable";

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const t = useT();
  const [gate, setGate] = useState<Gate>("checking");
  const [expired, setExpired] = useState(false);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getSessionState()
      .then((s) => setGate(!s.auth_required ? "open" : s.signed_in ? "signed-in" : "needs-sign-in"))
      .catch(() => setGate("unreachable"));
    const onSignedOut = () => {
      setExpired(true);
      setGate("needs-sign-in");
    };
    window.addEventListener(SIGNED_OUT_EVENT, onSignedOut);
    return () => window.removeEventListener(SIGNED_OUT_EVENT, onSignedOut);
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signIn(code);
      setCode("");
      setExpired(false);
      setGate("signed-in");
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  function onSignOut() {
    setToken(null);
    setExpired(false);
    setGate("needs-sign-in");
  }

  if (gate === "open") return <>{children}</>;
  if (gate === "signed-in")
    return (
      <>
        <div className="container">
          <button type="button" className="linklike signout" onClick={onSignOut}>
            {t.signOut}
          </button>
        </div>
        {children}
      </>
    );

  return (
    <main id="main" className="container">
      {gate === "checking" && <p className="note">{t.signInChecking}</p>}
      {gate === "unreachable" && (
        <p className="alert" role="alert">
          {t.signInUnreachable}
        </p>
      )}
      {gate === "needs-sign-in" && (
        <section className="card" aria-labelledby="signin-heading">
          <h1 id="signin-heading">{t.signInTitle}</h1>
          <p className="note compact">{t.signInIntro}</p>
          {expired && <p className="alert">{t.signInExpired}</p>}
          <form className="signin" onSubmit={onSubmit}>
            <label className="field">
              <span>{t.signInCodeLabel}</span>
              <input
                type="password"
                autoComplete="current-password"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
                maxLength={200}
              />
            </label>
            <button type="submit" disabled={busy || !code}>
              {busy ? t.signInBusy : t.signInButton}
            </button>
          </form>
          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
        </section>
      )}
    </main>
  );
}
