"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import { fetchPurchaseOrders, updatePOStatus, getToken, canWrite } from "@/lib/api";
import type { PurchaseOrder } from "@/lib/types";

const STATUS_STYLES: Record<string, string> = {
  in_transit: "bg-blue-100 text-blue-800",
  delivered: "bg-green-100 text-green-800",
  disputed: "bg-red-100 text-red-800",
  cancelled: "bg-slate-100 text-slate-500",
};

const VENDORS = [
  { id: "vendor_acme", name: "Acme Logistics Ltd" },
  { id: "vendor_beta", name: "Beta Freight Co" },
  { id: "vendor_gamma", name: "Gamma Supply Chain" },
];

export default function PurchaseOrdersPage() {
  const router = useRouter();
  const [vendorFilter, setVendorFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [updating, setUpdating] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  const { data: pos, isLoading, mutate } = useSWR<PurchaseOrder[]>(
    ["purchase-orders", vendorFilter, statusFilter],
    () => fetchPurchaseOrders(
      vendorFilter || statusFilter
        ? { vendor_id: vendorFilter || undefined, status: statusFilter || undefined }
        : undefined,
    ),
    { refreshInterval: 20000 },
  );

  const isWriter = canWrite();

  const handleStatusUpdate = async (po_number: string, newStatus: string) => {
    setUpdating(po_number);
    setError(null);
    try {
      await updatePOStatus(po_number, newStatus);
      await mutate();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Update failed");
    } finally {
      setUpdating(null);
    }
  };

  const totalInTransit = (pos ?? [])
    .filter((p) => p.status === "in_transit")
    .reduce((s, p) => s + p.total_value, 0);

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Purchase Orders</h1>
          <p className="text-slate-500 mt-1 text-sm">
            {pos?.length ?? "—"} orders · <strong>${totalInTransit.toLocaleString()}</strong> value in transit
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
          value={vendorFilter}
          onChange={(e) => setVendorFilter(e.target.value)}
          className="border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <option value="">All Vendors</option>
          {VENDORS.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <option value="">All Statuses</option>
          <option value="in_transit">In Transit</option>
          <option value="delivered">Delivered</option>
          <option value="disputed">Disputed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        {(vendorFilter || statusFilter) && (
          <button onClick={() => { setVendorFilter(""); setStatusFilter(""); }} className="text-xs text-slate-400 underline hover:text-slate-600">
            Clear
          </button>
        )}
      </div>

      {error && <div className="bg-red-50 border border-red-200 text-red-700 text-sm px-3 py-2 rounded-lg">{error}</div>}
      {isLoading && <p className="text-slate-400 text-sm">Loading purchase orders...</p>}

      {pos && pos.length === 0 && (
        <p className="text-center py-20 text-slate-400">No purchase orders match your filters.</p>
      )}

      {pos && pos.length > 0 && (
        <div className="space-y-4">
          {pos.map((po) => (
            <POCard
              key={po.po_number}
              po={po}
              canUpdate={isWriter}
              updating={updating === po.po_number}
              onStatusUpdate={handleStatusUpdate}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function POCard({
  po,
  canUpdate,
  updating,
  onStatusUpdate,
}: {
  po: PurchaseOrder;
  canUpdate: boolean;
  updating: boolean;
  onStatusUpdate: (po_number: string, status: string) => void;
}) {
  return (
    <div className="bg-white border rounded-xl p-6 space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="font-mono text-sm text-slate-500">{po.po_number}</div>
          <div className="font-semibold text-slate-900 mt-0.5">{po.vendor_name}</div>
          <div className="text-xs text-slate-400 mt-0.5">
            Created: {new Date(po.created_at).toLocaleDateString()} · Expected: {new Date(po.expected_delivery).toLocaleDateString()}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize ${STATUS_STYLES[po.status] ?? "bg-slate-100 text-slate-700"}`}>
            {po.status.replace("_", " ")}
          </span>
          <span className="font-bold text-slate-900">${po.total_value.toLocaleString()}</span>
        </div>
      </div>

      {/* Line items */}
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 border-b">
            <tr>
              <th className="text-left px-3 py-2 font-medium text-slate-500">SKU</th>
              <th className="text-left px-3 py-2 font-medium text-slate-500">Item</th>
              <th className="text-right px-3 py-2 font-medium text-slate-500">Qty</th>
              <th className="text-right px-3 py-2 font-medium text-slate-500">Unit Price</th>
              <th className="text-right px-3 py-2 font-medium text-slate-500">Line Total</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {po.items.map((item) => (
              <tr key={item.sku} className="text-slate-700">
                <td className="px-3 py-2 font-mono">{item.sku}</td>
                <td className="px-3 py-2">{item.name}</td>
                <td className="px-3 py-2 text-right">{item.quantity}</td>
                <td className="px-3 py-2 text-right">${item.unit_price.toLocaleString()}</td>
                <td className="px-3 py-2 text-right font-medium">${(item.quantity * item.unit_price).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Status update actions */}
      {canUpdate && po.status !== "delivered" && po.status !== "cancelled" && (
        <div className="flex gap-2">
          <span className="text-xs text-slate-500 self-center">Update status:</span>
          {po.status === "in_transit" && (
            <ActionButton
              label="Mark Delivered"
              color="bg-green-600 hover:bg-green-700"
              loading={updating}
              onClick={() => onStatusUpdate(po.po_number, "delivered")}
            />
          )}
          {po.status !== "disputed" && (
            <ActionButton
              label="Mark Disputed"
              color="bg-orange-600 hover:bg-orange-700"
              loading={updating}
              onClick={() => onStatusUpdate(po.po_number, "disputed")}
            />
          )}
          <ActionButton
            label="Cancel"
            color="bg-slate-500 hover:bg-slate-600"
            loading={updating}
            onClick={() => onStatusUpdate(po.po_number, "cancelled")}
          />
        </div>
      )}
    </div>
  );
}

function ActionButton({
  label, color, loading, onClick,
}: {
  label: string; color: string; loading: boolean; onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className={`${color} text-white text-xs px-3 py-1.5 rounded-lg disabled:opacity-50 transition-colors`}
    >
      {loading ? "Updating..." : label}
    </button>
  );
}
