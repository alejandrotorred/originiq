import type { Metadata } from "next";
import { Suspense } from "react";
import "./globals.css";
import AuthGate from "@/components/AuthGate";
import NavBar from "@/components/NavBar";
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
        <div className="demo-banner" role="note">
          <Text k="demoBanner" />
        </div>
        {/* usePathname() is request data: keep it inside Suspense (cacheComponents). */}
        <Suspense fallback={<div className="navbar" />}>
          <NavBar />
        </Suspense>
        <AuthGate>{children}</AuthGate>
        <footer className="disclaimer">
          <Text k="disclaimer" />
        </footer>
      </body>
    </html>
  );
}
