"use client";
import useSWR from "swr";
import { fetchClaims } from "@/lib/api";
import type { ClaimOutput } from "@/lib/types";

export default function AuditPage() {
  const { data: claims, error, isLoading } = useSWR<ClaimOutput[]>("claims-audit", fetchClaims);

  if (isLoading) return <div className="text-center py-20 text-slate-500">Loading audit log...</div>;
  if (error) return <div className="text-center py-20 text-red-500">Could not load audit data.</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Governance & Audit Log</h1>
        <p className="text-slate-500 mt-1">
          Every claim is processed through 5 agents with full token usage tracking and PII compliance.
        </p>
      </div>

      {/* Governance summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <GovernanceCard title="JWT RBAC" desc="All API routes require Bearer token. Roles: admin, warehouse_worker, claims_auditor." color="bg-green-50 border-green-200" />
        <GovernanceCard title="PII Scrubbing" desc="Regex-based redaction of SSN, credit cards, emails, phone numbers before any storage." color="bg-blue-50 border-blue-200" />
        <GovernanceCard title="Audit Trail" desc="Structlog JSON entries per claim: agent, model, tokens, PII detected, errors." color="bg-purple-50 border-purple-200" />
      </div>

      {/* Claims audit table */}
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b">
            <tr>
              {["Claim ID", "Vendor", "Severity", "Status", "Claim Value", "PO Number", "Compliance"].map((h) => (
                <th key={h} className="text-left px-4 py-3 font-medium text-slate-700">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {!claims?.length ? (
              <tr>
                <td colSpan={7} className="text-center py-10 text-slate-400">
                  No claims yet. <a href="/upload" className="underline text-blue-600">Run an inspection.</a>
                </td>
              </tr>
            ) : (
              claims.map((c) => (
                <tr key={c.claim_id} className="border-b last:border-0 hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{c.claim_id}</td>
                  <td className="px-4 py-3 text-slate-800">{c.inventory_impact.vendor_name}</td>
                  <td className="px-4 py-3 capitalize">{c.damage_assessment.severity}</td>
                  <td className="px-4 py-3 capitalize">{c.status}</td>
                  <td className="px-4 py-3">${c.total_claim_value.toLocaleString()}</td>
                  <td className="px-4 py-3 font-mono text-xs">{c.inventory_impact.po_number}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      c.policy_match.eligible_for_claim ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
                    }`}>
                      {c.policy_match.eligible_for_claim ? "Eligible" : "Ineligible"}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="text-sm text-slate-500 bg-slate-50 rounded-lg p-4 border">
        <strong>Structlog audit trail</strong> is written to server stdout in JSON format. Each line includes:
        job_id, claim_id, alert_level, status, total_claim_value, pii_detected, pii_types,
        total_input_tokens, total_output_tokens, vendor_id, severity.
      </div>
    </div>
  );
}

function GovernanceCard({ title, desc, color }: { title: string; desc: string; color: string }) {
  return (
    <div className={`rounded-xl border p-4 ${color}`}>
      <div className="font-semibold text-slate-800 mb-1">{title}</div>
      <div className="text-sm text-slate-600">{desc}</div>
    </div>
  );
}
