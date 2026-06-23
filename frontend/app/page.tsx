"use client";
import useSWR from "swr";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from "recharts";
import { fetchKpi } from "@/lib/api";
import type { KpiData } from "@/lib/types";

const SEVERITY_COLORS: Record<string, string> = {
  low: "#22c55e",
  medium: "#f59e0b",
  high: "#f97316",
  critical: "#ef4444",
};

const ALERT_COLORS: Record<string, string> = {
  info: "#3b82f6",
  warning: "#f59e0b",
  critical: "#ef4444",
};

export default function Dashboard() {
  const { data, error, isLoading } = useSWR<KpiData>("kpi", fetchKpi, { refreshInterval: 10000 });

  if (isLoading) return <div className="text-center py-20 text-slate-500">Loading KPI data...</div>;
  if (error) return (
    <div className="text-center py-20 text-red-500">
      Could not load KPI — is the backend running?<br />
      <a href="/upload" className="underline text-blue-600 mt-2 inline-block">Start a new inspection</a>
    </div>
  );

  const severityData = Object.entries(data?.by_severity ?? {}).map(([name, value]) => ({ name, value }));
  const alertData = Object.entries(data?.by_alert_level ?? {}).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">FreightAI — Operations Dashboard</h1>
        <p className="text-slate-500 mt-1">Zero-touch agentic freight damage claim system</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard label="Total Claims Processed" value={data?.total_claims ?? 0} />
        <KpiCard label="Avg Claim Value" value={`$${(data?.avg_claim_value ?? 0).toLocaleString()}`} />
        <KpiCard label="Total Claims Value" value={`$${(data?.total_claim_value ?? 0).toLocaleString()}`} />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border p-6">
          <h2 className="font-semibold text-slate-800 mb-4">Claims by Damage Severity</h2>
          {severityData.length === 0 ? (
            <p className="text-slate-400 text-sm">No claims yet. <a href="/upload" className="underline text-blue-600">Run an inspection.</a></p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={severityData}>
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {severityData.map((entry) => (
                    <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] ?? "#6366f1"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="bg-white rounded-xl border p-6">
          <h2 className="font-semibold text-slate-800 mb-4">Claims by Alert Level</h2>
          {alertData.length === 0 ? (
            <p className="text-slate-400 text-sm">No claims yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={alertData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {alertData.map((entry) => (
                    <Cell key={entry.name} fill={ALERT_COLORS[entry.name] ?? "#6366f1"} />
                  ))}
                </Pie>
                <Legend />
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Agent pipeline overview */}
      <div className="bg-white rounded-xl border p-6">
        <h2 className="font-semibold text-slate-800 mb-4">Agent Pipeline</h2>
        <div className="flex flex-wrap gap-2 items-center">
          {[
            { name: "Inspector", model: "Sonnet (Vision)", color: "bg-purple-100 text-purple-800" },
            { name: "Policy RAG", model: "Haiku (Text)", color: "bg-blue-100 text-blue-800" },
            { name: "Inventory ERP", model: "Haiku (Text)", color: "bg-teal-100 text-teal-800" },
            { name: "Claim Synthesis", model: "Sonnet (Text)", color: "bg-orange-100 text-orange-800" },
            { name: "Governance", model: "No LLM", color: "bg-green-100 text-green-800" },
          ].map((agent, i) => (
            <div key={agent.name} className="flex items-center gap-2">
              <div className={`px-3 py-2 rounded-lg text-xs font-medium ${agent.color}`}>
                <div className="font-bold">{agent.name}</div>
                <div className="opacity-70">{agent.model}</div>
              </div>
              {i < 4 && <span className="text-slate-400 font-bold">→</span>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function KpiCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-white rounded-xl border p-6">
      <div className="text-sm text-slate-500 mb-1">{label}</div>
      <div className="text-3xl font-bold text-slate-900">{value}</div>
    </div>
  );
}
