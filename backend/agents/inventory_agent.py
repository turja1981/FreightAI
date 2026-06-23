"""
InventoryAgent: ERP inventory and purchase order impact assessment.

Primary path  : LLM calls ERP MCP tools (list_purchase_orders, get_inventory_by_sku, search_inventory_by_name)
Fallback path : Direct ERP JSON tool calls + LiteLLM completion (when MCP unavailable)
"""
import json
from datetime import datetime, timezone

from backend.agents.state import AuditEntry, FreightState, InventoryImpact
from backend.core.llm import active_models, complete
from backend.tools.erp_tool import (
    get_inventory_by_skus,
    query_purchase_orders,
    search_inventory_by_name,
)

MCP_INVENTORY_PROMPT = """You are a warehouse inventory analyst with access to ERP MCP tools.

Given the damage assessment below, do the following:
1. Call list_purchase_orders (with vendor_id if known) to find relevant purchase orders.
2. For each damaged item identified, call get_inventory_by_sku (if SKU is known) \
or search_inventory_by_name to retrieve stock levels and unit values.

After reviewing the tool results, return ONLY valid JSON matching this exact schema:
{
  "po_number": "most relevant PO number (e.g. PO-2024-0891)",
  "vendor_id": "vendor identifier",
  "vendor_name": "vendor display name",
  "affected_skus": [
    {"sku": "SKU-001", "name": "Item Name", "quantity_affected": 5, "unit_value": 100.00}
  ],
  "total_po_value": 0.00,
  "estimated_loss_value": 0.00,
  "stock_impact": "brief description of impact on stock levels",
  "manufacturing_halt_risk": true|false
}

Set manufacturing_halt_risk to true only if critical components (electronics, industrial parts) \
are at high/critical severity and buffer stock is insufficient.
Return ONLY valid JSON. No markdown fences. No explanation."""

INVENTORY_SYSTEM_PROMPT = """You are a warehouse inventory analyst. You will be given:
1. Damage assessment data (JSON)
2. Purchase order data from the ERP system (JSON)
3. Inventory records from the ERP system (JSON)

Assess the inventory and financial impact. Return ONLY valid JSON matching this schema:
{
  "po_number": "most relevant PO number",
  "vendor_id": "vendor identifier",
  "vendor_name": "vendor display name",
  "affected_skus": [
    {"sku": "SKU-001", "name": "Item Name", "quantity_affected": 5, "unit_value": 100.00}
  ],
  "total_po_value": 0.00,
  "estimated_loss_value": 0.00,
  "stock_impact": "description of impact on stock levels",
  "manufacturing_halt_risk": true|false
}

Set manufacturing_halt_risk to true only if critical components (electronics, industrial parts) are
at high/critical severity and buffer stock is insufficient.
Return ONLY valid JSON, no markdown fences, no explanation."""


def inventory_agent(state: FreightState) -> dict:
    assessment = state.get("damage_assessment")
    if not assessment:
        return {"errors": state["errors"] + ["InventoryAgent: no damage_assessment in state"]}

    vendor_id = state.get("vendor_id")
    model_info = active_models()
    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="InventoryAgent",
        model_used=f"{model_info['provider']}/{model_info['light']}",
    )

    # ── Primary: MCP tool-use loop ────────────────────────────────────────────
    try:
        from backend.mcp.erp_mcp import run_mcp_tool_loop  # lazy import — avoids subprocess on startup

        affected_items_str = ", ".join(assessment.affected_items) if assessment.affected_items else "unknown items"
        user_msg = (
            f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
            f"Vendor ID: {vendor_id or 'unknown'}\n"
            f"Affected items identified: {affected_items_str}\n\n"
            "Look up the relevant purchase orders and inventory records, "
            "then return the inventory impact JSON."
        )

        raw, input_tokens, output_tokens = run_mcp_tool_loop(
            messages=[{"role": "user", "content": user_msg}],
            model_alias="light",
            system_prompt=MCP_INVENTORY_PROMPT,
            max_tokens=1024,
        )
        audit.input_tokens = input_tokens
        audit.output_tokens = output_tokens
        audit.model_used = f"{model_info['provider']}/{model_info['light']} (mcp)"

        data = json.loads(raw)
        impact = InventoryImpact(**data)
        return {
            "inventory_impact": impact,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as mcp_exc:
        # ── Fallback: direct ERP JSON + completion ────────────────────────────
        audit.model_used = f"{model_info['provider']}/{model_info['light']} (erp-fallback)"

        pos = query_purchase_orders(vendor_id)
        affected_items = assessment.affected_items or []
        inventory = get_inventory_by_skus(affected_items)
        if not inventory:
            keywords = [w for item in affected_items for w in item.split()]
            inventory = search_inventory_by_name(keywords[:5])

        user_message = (
            f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
            f"Purchase Orders:\n{json.dumps(pos, indent=2)}\n\n"
            f"Inventory Records:\n{json.dumps(inventory, indent=2)}\n\n"
            "Return the inventory impact JSON."
        )

        try:
            raw, input_tokens, output_tokens = complete(
                model_alias="light",
                system=INVENTORY_SYSTEM_PROMPT,
                user_message=user_message,
            )
            audit.input_tokens = input_tokens
            audit.output_tokens = output_tokens

            data = json.loads(raw)
            impact = InventoryImpact(**data)
            return {
                "inventory_impact": impact,
                "audit_entries": state["audit_entries"] + [audit],
            }

        except Exception as exc:
            audit.error = f"MCP: {mcp_exc} | ERP: {exc}"
            return {
                "errors": state["errors"] + [f"InventoryAgent: {exc}"],
                "audit_entries": state["audit_entries"] + [audit],
            }
