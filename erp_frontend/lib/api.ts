import type {
  ERPLoginResponse,
  InventoryItem,
  PurchaseOrder,
  ERPClaim,
  ERPDashboardKpi,
} from "./types";

// ── Token helpers ─────────────────────────────────────────────────────────────

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("erp_token");
}

export function getRole(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("erp_role");
}

export function setSession(token: string, role: string) {
  localStorage.setItem("erp_token", token);
  localStorage.setItem("erp_role", role);
}

export function clearSession() {
  localStorage.removeItem("erp_token");
  localStorage.removeItem("erp_role");
}

export function canWrite(): boolean {
  const role = getRole();
  return role === "erp_admin" || role === "erp_manager";
}

// ── Base fetch ────────────────────────────────────────────────────────────────

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers ?? {}),
    },
  });
  if (res.status === 401) {
    clearSession();
    window.location.href = "/login";
    throw new Error("Session expired");
  }
  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(detail.detail ?? res.statusText);
  }
  return res.json() as Promise<T>;
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export async function login(username: string, password: string): Promise<ERPLoginResponse> {
  const res = await fetch("/api/auth/token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Login failed" }));
    throw new Error(err.detail ?? "Login failed");
  }
  const data: ERPLoginResponse = await res.json();
  setSession(data.access_token, data.role);
  return data;
}

// ── Inventory ─────────────────────────────────────────────────────────────────

export async function fetchInventory(params?: { category?: string; q?: string }): Promise<InventoryItem[]> {
  const qs = new URLSearchParams();
  if (params?.category) qs.set("category", params.category);
  const query = qs.toString() ? `?${qs}` : "";

  if (params?.q) {
    return apiFetch<InventoryItem[]>(`/inventory/search/by-name?q=${encodeURIComponent(params.q)}`);
  }
  return apiFetch<InventoryItem[]>(`/inventory${query}`);
}

export const fetchInventoryKey = (params?: { category?: string; q?: string }) =>
  ["inventory", params?.category, params?.q].filter(Boolean).join("-") || "inventory";

// ── Purchase Orders ───────────────────────────────────────────────────────────

export async function fetchPurchaseOrders(params?: { vendor_id?: string; status?: string }): Promise<PurchaseOrder[]> {
  const qs = new URLSearchParams();
  if (params?.vendor_id) qs.set("vendor_id", params.vendor_id);
  if (params?.status) qs.set("status", params.status);
  const query = qs.toString() ? `?${qs}` : "";
  return apiFetch<PurchaseOrder[]>(`/purchase-orders${query}`);
}

export async function updatePOStatus(po_number: string, status: string): Promise<PurchaseOrder> {
  return apiFetch<PurchaseOrder>(`/purchase-orders/${po_number}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

// ── ERP Claims ────────────────────────────────────────────────────────────────

export async function fetchERPClaims(params?: { vendor_id?: string; status?: string }): Promise<ERPClaim[]> {
  const qs = new URLSearchParams();
  if (params?.vendor_id) qs.set("vendor_id", params.vendor_id);
  if (params?.status) qs.set("status", params.status);
  const query = qs.toString() ? `?${qs}` : "";
  return apiFetch<ERPClaim[]>(`/claims${query}`);
}

export async function updateClaimStatus(
  claim_id: string,
  status: string,
  reviewer_note?: string,
): Promise<ERPClaim> {
  return apiFetch<ERPClaim>(`/claims/${claim_id}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status, reviewer_note }),
  });
}

// ── Dashboard KPIs ────────────────────────────────────────────────────────────

export async function fetchDashboardKpi(): Promise<ERPDashboardKpi> {
  const [inventory, pos, claims] = await Promise.all([
    fetchInventory(),
    fetchPurchaseOrders(),
    fetchERPClaims(),
  ]);

  const totalInventoryValue = inventory.reduce(
    (sum, i) => sum + i.quantity_on_hand * i.unit_value,
    0,
  );
  const openPos = pos.filter((p) => p.status === "in_transit");
  const openPoValue = openPos.reduce((sum, p) => sum + p.total_value, 0);
  const pendingClaims = claims.filter(
    (c) => c.erp_status === "received" || c.erp_status === "under_review",
  );
  const totalClaimsValue = claims.reduce((sum, c) => sum + c.total_claim_value, 0);

  const claimsByStatus: Record<string, number> = {};
  for (const c of claims) {
    claimsByStatus[c.erp_status] = (claimsByStatus[c.erp_status] ?? 0) + 1;
  }

  return {
    inventory_count: inventory.length,
    total_inventory_value: totalInventoryValue,
    po_count: pos.length,
    open_po_value: openPoValue,
    claims_count: claims.length,
    pending_claims: pendingClaims.length,
    total_claims_value: totalClaimsValue,
    claims_by_status: claimsByStatus,
  };
}
