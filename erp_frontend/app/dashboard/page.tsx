"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { fetchDashboardKpi, getToken, getRole, clearSession } from "@/lib/api";
import type { ERPDashboardKpi } from "@/lib/types";

const STATUS_COLORS: Record<string, string> = {
  received: "#6366f1",
  under_review: "#f59e0b",
  approved: "#22c55e",
  rejected: "#ef4444",
  paid: "#14b8a6",
};

export default function Dashboard() {
  const router = useRouter();

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  const { data, error, isLoading } = useSWR<ERPDashboardKpi>(
    "erp-kpi",
    fetchDashboardKpi,
    { refreshInterval: 15000 },
  );

  const role = getRole();

  const handleLogout = () => {
    clearSession();
    router.push("/login");
  };

  if (isLoading) return <LoadingScreen />;
  if (error) return <ErrorScreen message={error.message} />;

  const claimStatusData = Object.entries(data?.claims_by_status ?? {}).map(([name, value]) => ({
    name: name.replace("_", " "),
    value,
    raw: name,
  }));

  return (
    <div className="space-y-8">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ERP Operations Dashboard</h1>
          <p className="text-slate-500 mt-1 text-sm">
            Logged in as <span className="font-medium text-emerald-700">{role}</span>
            {" · "}
            <button onClick={handleLogout} className="text-slate-400 hover:text-slate-600 underline text-xs">Sign out</button>
          </p>
        </div>
        <div className="flex gap-2">
          <QuickLink href="/inventory" label="Inventory" />
          <QuickLink href="/purchase-orders" label="Purchase Orders" />
          <QuickLink href="/claims" label="Claims Review" />
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <KpiCard
          label="Inventory SKUs"
          value={data?.inventory_count ?? 0}
          sub={`$${(data?.total_inventory_value ?? 0).toLocaleString()} total value`}
          color="bg-blue-50 border-blue-200"
          icon="📦"
        />
        <KpiCard
          label="Purchase Orders"
          value={data?.po_count ?? 0}
          sub={`$${(data?.open_po_value ?? 0).toLocaleString()} in transit`}
          color="bg-violet-50 border-violet-200"
          icon="📋"
        />
        <KpiCard
          label="ERP Claims"
          value={data?.claims_count ?? 0}
          sub={`${data?.pending_claims ?? 0} pending review`}
          color={(data?.pending_claims ?? 0) > 0 ? "bg-amber-50 border-amber-200" : "bg-emerald-50 border-emerald-200"}
          icon="⚠️"
        />
        <KpiCard
          label="Total Claim Value"
          value={`$${(data?.total_claims_value ?? 0).toLocaleString()}`}
          sub="across all ERP claims"
          color="bg-red-50 border-red-200"
          icon="💰"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border p-6">
          <h2 className="font-semibold text-slate-800 mb-4">Claims by ERP Status</h2>
          {claimStatusData.length === 0 ? (
            <EmptyChart message="No claims in ERP yet. They appear here once the FreightAI agent submits them." />
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={claimStatusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {claimStatusData.map((entry) => (
                    <Cell key={entry.raw} fill={STATUS_COLORS[entry.raw] ?? "#94a3b8"} />
                  ))}
                </Pie>
                <Legend />
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="bg-white rounded-xl border p-6">
          <h2 className="font-semibold text-slate-800 mb-4">Claim Count by Status</h2>
          {claimStatusData.length === 0 ? (
            <EmptyChart message="No claims yet." />
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={claimStatusData}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {claimStatusData.map((entry) => (
                    <Cell key={entry.raw} fill={STATUS_COLORS[entry.raw] ?? "#94a3b8"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* RBAC info */}
      <div className="bg-white rounded-xl border p-6">
        <h2 className="font-semibold text-slate-800 mb-3">Your Role & Permissions</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { action: "View Inventory", allowed: true },
            { action: "View Purchase Orders", allowed: true },
            { action: "View Claims", allowed: true },
            { action: "Update PO Status", allowed: role === "erp_admin" || role === "erp_manager" },
            { action: "Approve / Reject Claims", allowed: role === "erp_admin" || role === "erp_manager" },
            { action: "Delete Claims", allowed: role === "erp_admin" },
          ].map((p) => (
            <div key={p.action} className={`flex items-center gap-2 text-sm px-3 py-2 rounded-lg border ${p.allowed ? "bg-emerald-50 border-emerald-200 text-emerald-800" : "bg-slate-50 border-slate-200 text-slate-400"}`}>
              <span>{p.allowed ? "✓" : "✗"}</span>
              <span>{p.action}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function KpiCard({ label, value, sub, color, icon }: { label: string; value: string | number; sub: string; color: string; icon: string }) {
  return (
    <div className={`rounded-xl border p-5 ${color}`}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">{label}</span>
        <span className="text-lg">{icon}</span>
      </div>
      <div className="text-2xl font-bold text-slate-900">{value}</div>
      <div className="text-xs text-slate-500 mt-1">{sub}</div>
    </div>
  );
}

function QuickLink({ href, label }: { href: string; label: string }) {
  return (
    <a href={href} className="px-3 py-1.5 bg-emerald-700 text-white text-xs rounded-lg hover:bg-emerald-800 transition-colors">
      {label}
    </a>
  );
}

function EmptyChart({ message }: { message: string }) {
  return <p className="text-slate-400 text-sm py-8 text-center">{message}</p>;
}

function LoadingScreen() {
  return <div className="text-center py-20 text-slate-500">Loading ERP dashboard...</div>;
}

function ErrorScreen({ message }: { message: string }) {
  return (
    <div className="text-center py-20 text-red-500">
      <p>Could not load ERP data</p>
      <p className="text-sm mt-1 text-slate-400">{message}</p>
      <p className="text-sm mt-2">Is the ERP service running on port 8001?</p>
      <a href="/login" className="text-emerald-600 underline mt-2 inline-block text-sm">Back to login</a>
    </div>
  );
}
