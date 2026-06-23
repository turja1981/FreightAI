export interface ERPUser {
  username: string;
  role: "erp_admin" | "erp_manager" | "erp_viewer" | "erp_service";
}

export interface ERPLoginResponse {
  access_token: string;
  token_type: string;
  role: string;
}

export interface InventoryItem {
  sku: string;
  name: string;
  category: string;
  quantity_on_hand: number;
  unit_value: number;
  fragile?: boolean;
  hazmat?: boolean;
  min_reorder_qty?: number;
}

export interface PurchaseOrderItem {
  sku: string;
  name: string;
  quantity: number;
  unit_price: number;
}

export interface PurchaseOrder {
  po_number: string;
  vendor_id: string;
  vendor_name: string;
  items: PurchaseOrderItem[];
  total_value: number;
  status: "in_transit" | "delivered" | "disputed" | "cancelled";
  created_at: string;
  expected_delivery: string;
}

export interface AffectedSku {
  sku: string;
  name?: string;
  quantity_affected?: number;
  unit_value?: number;
}

export interface ERPClaim {
  claim_id: string;
  po_number: string;
  vendor_id: string;
  vendor_name: string;
  damage_severity: string;
  damage_types: string[];
  affected_skus: AffectedSku[];
  total_claim_value: number;
  alert_level: string;
  status: string;
  recommended_action: string;
  claim_narrative: string;
  submitted_by: string;
  erp_received_at: string;
  erp_status: "received" | "under_review" | "approved" | "rejected" | "paid";
  reviewed_by?: string;
  reviewed_at?: string;
  reviewer_note?: string;
  received_by: string;
}

export interface ERPDashboardKpi {
  inventory_count: number;
  total_inventory_value: number;
  po_count: number;
  open_po_value: number;
  claims_count: number;
  pending_claims: number;
  total_claims_value: number;
  claims_by_status: Record<string, number>;
}
