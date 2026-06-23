"use client";
import useSWR from "swr";
import { fetchClaims } from "@/lib/api";
import type { ClaimOutput } from "@/lib/types";
import { ClaimCard } from "@/components/ClaimCard";

export default function ClaimsPage() {
  const { data: claims, error, isLoading } = useSWR<ClaimOutput[]>("claims", fetchClaims, { refreshInterval: 5000 });

  if (isLoading) return <div className="text-center py-20 text-slate-500">Loading claims...</div>;
  if (error) return <div className="text-center py-20 text-red-500">Could not load claims. Is the backend running?</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Freight Claims</h1>
          <p className="text-slate-500 mt-1 text-sm">{claims?.length ?? 0} claims processed by the AI pipeline</p>
        </div>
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
