import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FreightAI — Agentic Freight Reconciliation",
  description: "Zero-touch freight damage claim processing powered by multimodal AI agents",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50 font-sans">
        <nav className="bg-slate-900 text-white px-6 py-4 flex items-center gap-6">
          <span className="font-bold text-lg tracking-tight">FreightAI</span>
          <a href="/" className="text-slate-300 hover:text-white text-sm">Dashboard</a>
          <a href="/upload" className="text-slate-300 hover:text-white text-sm">New Inspection</a>
          <a href="/claims" className="text-slate-300 hover:text-white text-sm">Claims</a>
          <a href="/audit" className="text-slate-300 hover:text-white text-sm">Audit</a>
        </nav>
        <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
