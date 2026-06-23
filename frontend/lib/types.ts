export interface DamageAssessment {
  severity: "low" | "medium" | "high" | "critical";
  damage_types: string[];
  confidence: number;
  description: string;
  affected_items: string[];
  po_number_hint: string | null;
}

export interface PolicyMatch {
  vendor_id: string;
  eligible_for_claim: boolean;
  sla_clause: string;
  max_claim_value: number;
  claim_window_days: number;
  required_evidence: string[];
  exclusion_applies: boolean;
  exclusion_reason: string | null;
}

export interface InventoryImpact {
  po_number: string;
  vendor_id: string;
  vendor_name: string;
  affected_skus: Array<{
    sku: string;
    name: string;
    quantity_affected: number;
    unit_value: number;
  }>;
  total_po_value: number;
  estimated_loss_value: number;
  stock_impact: string;
  manufacturing_halt_risk: boolean;
}

export interface ClaimOutput {
  claim_id: string;
  status: "draft" | "submitted" | "escalated" | "rejected";
  alert_level: "info" | "warning" | "critical";
  recommended_action: string;
  damage_assessment: DamageAssessment;
  policy_match: PolicyMatch;
  inventory_impact: InventoryImpact;
  total_claim_value: number;
  claim_narrative: string;
}

export interface ProcessResponse {
  job_id: string;
  claim_id: string | null;
  status: string | null;
  alert_level: string | null;
  total_claim_value: number | null;
  compliance_passed: boolean;
  errors: string[];
}

export interface KpiData {
  total_claims: number;
  avg_claim_value: number;
  total_claim_value: number;
  by_severity: Record<string, number>;
  by_alert_level: Record<string, number>;
}
