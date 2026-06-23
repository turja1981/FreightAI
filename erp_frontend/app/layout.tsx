import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FreightAI ERP — Operations Portal",
  description: "ERP management portal for inventory, purchase orders, and claims review",
};

export default function ERPLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50 font-sans">
        <nav className="bg-emerald-900 text-white px-6 py-4 flex items-center gap-6">
          <div className="flex items-center gap-2 mr-2">
            <span className="text-emerald-400 font-bold text-xl">▦</span>
            <span className="font-bold text-lg tracking-tight">FreightAI ERP</span>
            <span className="text-emerald-400 text-xs px-2 py-0.5 bg-emerald-800 rounded-full">port 3001</span>
          </div>
          <a href="/dashboard" className="text-emerald-200 hover:text-white text-sm">Dashboard</a>
          <a href="/inventory" className="text-emerald-200 hover:text-white text-sm">Inventory</a>
          <a href="/purchase-orders" className="text-emerald-200 hover:text-white text-sm">Purchase Orders</a>
          <a href="/claims" className="text-emerald-200 hover:text-white text-sm">Claims Review</a>
          <div className="ml-auto">
            <ERPUserBadge />
          </div>
        </nav>
        <main className="max-w-7xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  );
}

function ERPUserBadge() {
  return (
    <div id="erp-user-badge" className="text-emerald-200 text-xs" />
  );
}
