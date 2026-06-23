"""InventoryAgent: ERP impact assessment using Claude Haiku (text-only)."""
import json
from datetime import datetime, timezone

import anthropic

from backend.agents.state import AuditEntry, FreightState, InventoryImpact
from backend.config import settings
from backend.tools.erp_tool import (
    get_inventory_by_skus,
    query_purchase_orders,
    search_inventory_by_name,
)

HAIKU = "claude-haiku-4-5-20251001"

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
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    assessment = state.get("damage_assessment")

    if not assessment:
        return {
            "errors": state["errors"] + ["InventoryAgent: no damage_assessment in state"],
        }

    vendor_id = state.get("vendor_id")
    pos = query_purchase_orders(vendor_id)

    # Try SKU-based lookup first, fall back to keyword search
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

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="InventoryAgent",
        model_used=HAIKU,
    )

    try:
        response = client.messages.create(
            model=HAIKU,
            max_tokens=1024,
            system=INVENTORY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = response.content[0].text.strip()
        audit.input_tokens = response.usage.input_tokens
        audit.output_tokens = response.usage.output_tokens

        data = json.loads(raw)
        impact = InventoryImpact(**data)
        return {
            "inventory_impact": impact,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as exc:
        audit.error = str(exc)
        return {
            "errors": state["errors"] + [f"InventoryAgent: {exc}"],
            "audit_entries": state["audit_entries"] + [audit],
        }
