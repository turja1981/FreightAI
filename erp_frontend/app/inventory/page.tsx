"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import { fetchInventory, getToken } from "@/lib/api";
import type { InventoryItem } from "@/lib/types";

const CATEGORY_COLORS: Record<string, string> = {
  Electronics: "bg-blue-100 text-blue-800",
  Appliances: "bg-purple-100 text-purple-800",
  Furniture: "bg-amber-100 text-amber-800",
  Chemicals: "bg-red-100 text-red-800",
};

export default function InventoryPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(t);
  }, [search]);

  const fetcher = () => fetchInventory(
    debouncedSearch ? { q: debouncedSearch } : category ? { category } : undefined,
  );

  const { data: items, error, isLoading, mutate } = useSWR<InventoryItem[]>(
    ["inventory", debouncedSearch, category],
    fetcher,
    { refreshInterval: 30000 },
  );

  const categories = Array.from(new Set((items ?? []).map((i) => i.category))).filter(Boolean);

  const totalValue = (items ?? []).reduce((s, i) => s + i.quantity_on_hand * i.unit_value, 0);

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Inventory</h1>
          <p className="text-slate-500 mt-1 text-sm">
            {items?.length ?? "—"} SKUs · Total value: <strong>${totalValue.toLocaleString()}</strong>
          </p>
        </div>
        <button
          onClick={() => mutate()}
          className="px-3 py-1.5 text-xs bg-emerald-700 text-white rounded-lg hover:bg-emerald-800"
        >
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setCategory(""); }}
          placeholder="Search by name or keyword..."
          className="border rounded-lg px-3 py-2 text-sm w-64 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        />
        <select
          value={category}
          onChange={(e) => { setCategory(e.target.value); setSearch(""); }}
          className="border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        {(search || category) && (
          <button
            onClick={() => { setSearch(""); setCategory(""); }}
            className="text-xs text-slate-400 hover:text-slate-600 underline"
          >
            Clear filters
          </button>
        )}
      </div>

      {isLoading && <p className="text-slate-400 text-sm">Loading inventory...</p>}
      {error && <p className="text-red-500 text-sm">Error: {error.message}</p>}

      {items && items.length === 0 && (
        <p className="text-center py-20 text-slate-400">No items found.</p>
      )}

      {items && items.length > 0 && (
        <div className="bg-white rounded-xl border overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b">
              <tr>
                <th className="text-left px-4 py-3 font-medium text-slate-600">SKU</th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">Name</th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">Category</th>
                <th className="text-right px-4 py-3 font-medium text-slate-600">Qty on Hand</th>
                <th className="text-right px-4 py-3 font-medium text-slate-600">Unit Value</th>
                <th className="text-right px-4 py-3 font-medium text-slate-600">Total Value</th>
                <th className="text-center px-4 py-3 font-medium text-slate-600">Flags</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((item) => (
                <InventoryRow key={item.sku} item={item} />
              ))}
            </tbody>
            <tfoot className="bg-slate-50 border-t">
              <tr>
                <td colSpan={5} className="px-4 py-3 text-sm font-medium text-slate-600 text-right">
                  Total Inventory Value
                </td>
                <td className="px-4 py-3 text-sm font-bold text-slate-900 text-right">
                  ${totalValue.toLocaleString()}
                </td>
                <td />
              </tr>
            </tfoot>
          </table>
        </div>
      )}
    </div>
  );
}

function InventoryRow({ item }: { item: InventoryItem }) {
  const totalValue = item.quantity_on_hand * item.unit_value;
  const isLowStock = item.min_reorder_qty != null && item.quantity_on_hand < item.min_reorder_qty;

  return (
    <tr className="hover:bg-slate-50 transition-colors">
      <td className="px-4 py-3 font-mono text-xs text-slate-600">{item.sku}</td>
      <td className="px-4 py-3 font-medium text-slate-900">
        {item.name}
        {isLowStock && (
          <span className="ml-2 text-xs text-red-600 font-normal">⚠ low stock</span>
        )}
      </td>
      <td className="px-4 py-3">
        <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${CATEGORY_COLORS[item.category] ?? "bg-slate-100 text-slate-700"}`}>
          {item.category}
        </span>
      </td>
      <td className="px-4 py-3 text-right text-slate-700">{item.quantity_on_hand}</td>
      <td className="px-4 py-3 text-right text-slate-700">${item.unit_value.toLocaleString()}</td>
      <td className="px-4 py-3 text-right font-medium text-slate-900">${totalValue.toLocaleString()}</td>
      <td className="px-4 py-3 text-center">
        <div className="flex gap-1 justify-center">
          {item.fragile && <span title="Fragile" className="text-xs px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded">FRAGILE</span>}
          {item.hazmat && <span title="Hazardous Material" className="text-xs px-1.5 py-0.5 bg-red-100 text-red-700 rounded">HAZMAT</span>}
        </div>
      </td>
    </tr>
  );
}
