"use client";
import useSWR from "swr";
import { fetchClaims } from "@/lib/api";
import type { ClaimOutput } from "@/lib/types";

const SEVERITY_BADGE: Record<string, string> = {
  low: "bg-green-100 text-green-800",
  medium: "bg-yellow-100 text-yellow-800",
  high: "bg-orange-100 text-orange-800",
  critical: "bg-red-100 text-red-800",
};

const ALERT_BADGE: Record<string, string> = {
  info: "bg-blue-100 text-blue-800",
  warning: "bg-yellow-100 text-yellow-800",
  critical: "bg-red-100 text-red-800",
};

const STATUS_BADGE: Record<string, string> = {
  draft: "bg-slate-100 text-slate-700",
  submitted: "bg-blue-100 text-blue-800",
  escalated: "bg-orange-100 text-orange-800",
  rejected: "bg-red-100 text-red-800",
};

export default function ClaimsPage() {
  const { data: claims, error, isLoading } = useSWR<ClaimOutput[]>("claims", fetchClaims, { refreshInterval: 5000 });

  if (isLoading) return <div className="text-center py-20 text-slate-500">Loading claims...</div>;
  if (error) return <div className="text-center py-20 text-red-500">Could not load claims. Is the backend running?</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Freight Claims</h1>
        <a href="/upload" className="bg-slate-900 text-white px-4 py-2 rounded-lg text-sm hover:bg-slate-800">
          New Inspection
        </a>
      </div>

      {!claims?.length ? (
        <div className="text-center py-20 text-slate-500">
          No claims yet. <a href="/upload" className="underline text-blue-600">Run an inspection.</a>
        </div>
      ) : (
        <div className="space-y-4">
          {claims.map((claim) => (
            <ClaimCard key={claim.claim_id} claim={claim} />
          ))}
        </div>
      )}
    </div>
  );
}

function ClaimCard({ claim }: { claim: ClaimOutput }) {
  return (
    <div className="bg-white border rounded-xl p-6 space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="font-mono text-sm text-slate-500">{claim.claim_id}</div>
          <div className="font-semibold text-slate-900 mt-0.5">{claim.inventory_impact.vendor_name}</div>
        </div>
        <div className="flex gap-2 flex-wrap justify-end">
          <Badge text={claim.damage_assessment.severity} className={SEVERITY_BADGE[claim.damage_assessment.severity]} />
          <Badge text={claim.alert_level} className={ALERT_BADGE[claim.alert_level]} />
          <Badge text={claim.status} className={STATUS_BADGE[claim.status]} />
        </div>
      </div>

      <p className="text-slate-600 text-sm">{claim.claim_narrative}</p>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
        <Stat label="PO Number" value={claim.inventory_impact.po_number} />
        <Stat label="Claim Value" value={`$${claim.total_claim_value.toLocaleString()}`} />
        <Stat label="Confidence" value={`${(claim.damage_assessment.confidence * 100).toFixed(0)}%`} />
        <Stat label="Eligible" value={claim.policy_match.eligible_for_claim ? "Yes" : "No"} />
      </div>

      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-sm text-amber-800">
        <strong>Action: </strong>{claim.recommended_action}
      </div>

      {claim.inventory_impact.manufacturing_halt_risk && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-800 font-medium">
          Manufacturing halt risk detected — escalate immediately
        </div>
      )}
    </div>
  );
}

function Badge({ text, className }: { text: string; className: string }) {
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${className}`}>{text}</span>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-slate-500">{label}</div>
      <div className="font-medium text-slate-800">{value}</div>
    </div>
  );
}
