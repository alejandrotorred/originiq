import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { Suspense } from "react";
import "./globals.css";
import AuthGate from "@/components/AuthGate";
import NavBar from "@/components/NavBar";
import Text from "@/components/Text";
import { copy } from "@/lib/copy";

// Inter is downloaded at build time and served from our own site:
// the browser never calls Google (D-053). It sets the --font-inter variable
// that globals.css uses in --font-sans.
const inter = Inter({ subsets: ["latin"], display: "swap", variable: "--font-inter" });

// Tab titles are set on the server in English; LanguageSwitch switches them.
export const metadata: Metadata = {
  title: copy.en.appName,
  description: copy.en.tagline,
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={inter.variable}>
      <body>
        {/* First stop for the keyboard: jump past the menu to the page itself. */}
        <a href="#main" className="skip-link">
          <Text k="skipToContent" />
        </a>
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
