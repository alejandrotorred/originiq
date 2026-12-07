import type { Metadata } from "next";
import "./globals.css";
import AuthGate from "@/components/AuthGate";
import LanguageSwitch from "@/components/LanguageSwitch";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

// Tab titles are set on the server, so they stay in English.
export const metadata: Metadata = {
  title: copy.en.appName,
  description: copy.en.tagline,
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="topbar">
          <div className="demo-banner" role="note">
            <Text k="demoBanner" />
          </div>
          <LanguageSwitch />
        </div>
        <AuthGate>{children}</AuthGate>
        <footer className="disclaimer">
          <Text k="disclaimer" />
        </footer>
      </body>
    </html>
  );
}
