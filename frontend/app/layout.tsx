import type { Metadata } from "next";
import "./globals.css";
import { t } from "@/lib/copy";

export const metadata: Metadata = {
  title: t.appName,
  description: t.tagline,
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="demo-banner" role="note">{t.demoBanner}</div>
        {children}
        <footer className="disclaimer">{t.disclaimer}</footer>
      </body>
    </html>
  );
}
