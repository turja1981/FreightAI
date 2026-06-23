"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import { fetchERPClaims, updateClaimStatus, getToken, canWrite } from "@/lib/api";
import type { ERPClaim } from "@/lib/types";

const ERP_STATUS_STYLES: Record<string, string> = {
  received: "bg-indigo-100 text-indigo-800",
  under_review: "bg-amber-100 text-amber-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
  paid: "bg-teal-100 text-teal-800",
};

const SEVERITY_STYLES: Record<string, string> = {
  low: "bg-green-100 text-green-800",
  medium: "bg-yellow-100 text-yellow-800",
  high: "bg-orange-100 text-orange-800",
  critical: "bg-red-100 text-red-800",
};

const ALERT_STYLES: Record<string, string> = {
  info: "bg-blue-100 text-blue-800",
  warning: "bg-yellow-100 text-yellow-800",
  critical: "bg-red-100 text-red-800",
};

export default function ERPClaimsPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState("");
  const [vendorFilter, setVendorFilter] = useState("");
  const [reviewingId, setReviewingId] = useState<string | null>(null);
  const [reviewNote, setReviewNote] = useState("");
  const [updating, setUpdating] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  const { data: claims, isLoading, error, mutate } = useSWR<ERPClaim[]>(
    ["erp-claims", statusFilter, vendorFilter],
    () => fetchERPClaims(
      statusFilter || vendorFilter
        ? { status: statusFilter || undefined, vendor_id: vendorFilter || undefined }
        : undefined,
    ),
    { refreshInterval: 10000 },
  );

  const isWriter = canWrite();

  const handleAction = async (claim_id: string, newStatus: string) => {
    setUpdating(true);
    setActionError(null);
    try {
      await updateClaimStatus(claim_id, newStatus, reviewNote || undefined);
      setReviewingId(null);
      setReviewNote("");
      await mutate();
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Update failed");
    } finally {
      setUpdating(false);
    }
  };

  const pendingCount = (claims ?? []).filter(
    (c) => c.erp_status === "received" || c.erp_status === "under_review",
  ).length;

  const uniqueVendors = Array.from(new Set((claims ?? []).map((c) => c.vendor_id)));

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ERP Claims Review</h1>
          <p className="text-slate-500 mt-1 text-sm">
            {claims?.length ?? "—"} total claims
            {pendingCount > 0 && (
              <span className="ml-2 text-amber-700 font-medium">· {pendingCount} awaiting review</span>
            )}
          </p>
        </div>
        {!isWriter && (
          <span className="text-xs text-slate-400 bg-slate-100 px-2 py-1 rounded-full">
            Read-only — viewer role
          </span>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <option value="">All ERP Statuses</option>
          <option value="received">Received</option>
          <option value="under_review">Under Review</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="paid">Paid</option>
        </select>
        {uniqueVendors.length > 1 && (
          <select
            value={vendorFilter}
            onChange={(e) => setVendorFilter(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
          >
            <option value="">All Vendors</option>
            {uniqueVendors.map((v) => <option key={v} value={v}>{v}</option>)}
          </select>
        )}
        {(statusFilter || vendorFilter) && (
          <button onClick={() => { setStatusFilter(""); setVendorFilter(""); }} className="text-xs text-slate-400 underline hover:text-slate-600">
            Clear
          </button>
        )}
      </div>

      {isLoading && <p className="text-slate-400 text-sm">Loading ERP claims...</p>}
      {error && <p className="text-red-500 text-sm">Error: {error.message}</p>}

      {claims && claims.length === 0 && (
        <div className="text-center py-20 text-slate-400">
          <p>No claims in the ERP system yet.</p>
          <p className="text-sm mt-1">Claims appear here after the FreightAI agent submits them via the governance check.</p>
        </div>
      )}

      {claims && claims.length > 0 && (
        <div className="space-y-4">
          {claims.map((claim) => (
            <ClaimReviewCard
              key={claim.claim_id}
              claim={claim}
              canReview={isWriter}
              isReviewing={reviewingId === claim.claim_id}
              reviewNote={reviewNote}
              updating={updating}
              actionError={reviewingId === claim.claim_id ? actionError : null}
              onStartReview={() => { setReviewingId(claim.claim_id); setReviewNote(""); setActionError(null); }}
              onCancelReview={() => { setReviewingId(null); setReviewNote(""); }}
              onNoteChange={setReviewNote}
              onAction={(status) => handleAction(claim.claim_id, status)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ClaimReviewCard({
  claim,
  canReview,
  isReviewing,
  reviewNote,
  updating,
  actionError,
  onStartReview,
  onCancelReview,
  onNoteChange,
  onAction,
}: {
  claim: ERPClaim;
  canReview: boolean;
  isReviewing: boolean;
  reviewNote: string;
  updating: boolean;
  actionError: string | null;
  onStartReview: () => void;
  onCancelReview: () => void;
  onNoteChange: (note: string) => void;
  onAction: (status: string) => void;
}) {
  const isPending = claim.erp_status === "received" || claim.erp_status === "under_review";
  const receivedAt = new Date(claim.erp_received_at).toLocaleString();

  return (
    <div className={`bg-white border rounded-xl p-6 space-y-4 ${isPending && canReview ? "border-amber-200" : ""}`}>
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="font-mono text-sm text-slate-500">{claim.claim_id}</div>
          <div className="font-semibold text-slate-900 mt-0.5">{claim.vendor_name}</div>
          <div className="text-xs text-slate-400 mt-0.5">
            PO: <span className="font-medium">{claim.po_number}</span>
            {" · "}Received: {receivedAt}
            {" · "}Submitted by: <span className="font-medium">{claim.submitted_by}</span>
          </div>
        </div>
        <div className="flex gap-2 flex-wrap justify-end">
          <Badge text={claim.damage_severity} cls={SEVERITY_STYLES[claim.damage_severity]} />
          <Badge text={claim.alert_level} cls={ALERT_STYLES[claim.alert_level]} />
          <Badge text={claim.erp_status.replace("_", " ")} cls={ERP_STATUS_STYLES[claim.erp_status]} />
        </div>
      </div>

      {/* Narrative */}
      <p className="text-slate-600 text-sm">{claim.claim_narrative}</p>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
        <Stat label="Claim Value" value={`$${claim.total_claim_value.toLocaleString()}`} />
        <Stat label="Damage Types" value={claim.damage_types.join(", ") || "—"} />
        <Stat label="Affected SKUs" value={claim.affected_skus.length.toString()} />
        <Stat label="AI Status" value={claim.status} />
      </div>

      {/* Affected SKUs */}
      {claim.affected_skus.length > 0 && (
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 border-b">
              <tr>
                <th className="text-left px-3 py-2 font-medium text-slate-500">SKU</th>
                <th className="text-left px-3 py-2 font-medium text-slate-500">Name</th>
                <th className="text-right px-3 py-2 font-medium text-slate-500">Qty Affected</th>
                <th className="text-right px-3 py-2 font-medium text-slate-500">Unit Value</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {claim.affected_skus.map((s, i) => (
                <tr key={i} className="text-slate-700">
                  <td className="px-3 py-2 font-mono">{s.sku}</td>
                  <td className="px-3 py-2">{s.name ?? "—"}</td>
                  <td className="px-3 py-2 text-right">{s.quantity_affected ?? "—"}</td>
                  <td className="px-3 py-2 text-right">{s.unit_value != null ? `$${s.unit_value}` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Recommended action */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-sm text-amber-800">
        <strong>AI Recommendation: </strong>{claim.recommended_action}
      </div>

      {/* Reviewer info (if already reviewed) */}
      {claim.reviewed_by && (
        <div className="bg-slate-50 border rounded-lg p-3 text-xs text-slate-600">
          Reviewed by <strong>{claim.reviewed_by}</strong> at {new Date(claim.reviewed_at!).toLocaleString()}
          {claim.reviewer_note && <div className="mt-1">Note: {claim.reviewer_note}</div>}
        </div>
      )}

      {/* Review actions */}
      {canReview && isPending && !isReviewing && (
        <div className="flex gap-2">
          <button
            onClick={onStartReview}
            className="text-xs bg-emerald-700 text-white px-3 py-1.5 rounded-lg hover:bg-emerald-800"
          >
            Review Claim
          </button>
          {claim.erp_status === "received" && (
            <button
              onClick={() => onAction("under_review")}
              disabled={updating}
              className="text-xs bg-amber-600 text-white px-3 py-1.5 rounded-lg hover:bg-amber-700 disabled:opacity-50"
            >
              Mark Under Review
            </button>
          )}
        </div>
      )}

      {/* Review panel */}
      {isReviewing && (
        <div className="border rounded-xl p-4 space-y-3 bg-slate-50">
          <h3 className="font-medium text-slate-800 text-sm">Add Reviewer Decision</h3>
          <textarea
            value={reviewNote}
            onChange={(e) => onNoteChange(e.target.value)}
            placeholder="Reviewer note (optional)..."
            rows={2}
            className="w-full border rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
          {actionError && (
            <p className="text-red-600 text-xs">{actionError}</p>
          )}
          <div className="flex gap-2">
            <button
              onClick={() => onAction("approved")}
              disabled={updating}
              className="text-xs bg-green-600 text-white px-4 py-1.5 rounded-lg hover:bg-green-700 disabled:opacity-50 font-medium"
            >
              {updating ? "Saving..." : "Approve"}
            </button>
            <button
              onClick={() => onAction("rejected")}
              disabled={updating}
              className="text-xs bg-red-600 text-white px-4 py-1.5 rounded-lg hover:bg-red-700 disabled:opacity-50 font-medium"
            >
              {updating ? "Saving..." : "Reject"}
            </button>
            <button
              onClick={() => onAction("paid")}
              disabled={updating}
              className="text-xs bg-teal-600 text-white px-4 py-1.5 rounded-lg hover:bg-teal-700 disabled:opacity-50 font-medium"
            >
              {updating ? "Saving..." : "Mark Paid"}
            </button>
            <button
              onClick={onCancelReview}
              disabled={updating}
              className="text-xs text-slate-500 hover:text-slate-700 px-2 py-1.5"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function Badge({ text, cls }: { text: string; cls: string }) {
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${cls}`}>{text}</span>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-slate-500">{label}</div>
      <div className="font-medium text-slate-800 text-sm truncate">{value}</div>
    </div>
  );
}
