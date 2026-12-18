import type { Metadata } from "next";
import { Fraunces, IBM_Plex_Mono, Sora } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const sora = Sora({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sora",
  display: "swap",
});

const fraunces = Fraunces({
  subsets: ["latin"],
  weight: ["600", "700"],
  variable: "--font-fraunces",
  display: "swap",
});

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "AdCopy Guard — Meta / Google / TikTok ad copy QA",
  description:
    "Deterministic ad copy checker for Meta, Google, and TikTok: character limits, CTA allow-list, banned claims, caps/emoji/spam flags. PASS / FIX / BLOCK.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${sora.variable} ${fraunces.variable} ${ibmPlexMono.variable}`}
    >
      <body>
        <div className="page-shell">
          <header className="site-header">
            <Link className="brand" href="/">
              AdCopy Guard
            </Link>
            <nav className="nav-links">
              <a href="/api/health">Health</a>
              <a href="/api/rules">Rules</a>
              <a href="https://github.com/darhaiderimam/adcopy-guard">
                GitHub
              </a>
            </nav>
          </header>
          <main>{children}</main>
          <footer className="site-footer">
            <p>
              AdCopy Guard · paid social copy QA ·{" "}
              <a href="https://github.com/darhaiderimam">darhaiderimam</a> · MIT
            </p>
          </footer>
        </div>
      </body>
    </html>
  );
}
