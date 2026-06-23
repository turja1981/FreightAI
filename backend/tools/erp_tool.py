"""Mock ERP tool: queries inventory.json and purchase_orders.json."""
import json
from pathlib import Path
from typing import Any

_DATA_DIR = Path(__file__).parent.parent / "data"


def _load_json(filename: str) -> list[dict[str, Any]]:
    with open(_DATA_DIR / filename, "r") as f:
        return json.load(f)


def query_purchase_orders(vendor_id: str | None) -> list[dict[str, Any]]:
    """Return all POs for the given vendor (or all POs if vendor_id is None)."""
    pos = _load_json("purchase_orders.json")
    if not vendor_id:
        return pos
    return [po for po in pos if po.get("vendor_id") == vendor_id]


def get_inventory_by_skus(skus: list[str]) -> list[dict[str, Any]]:
    """Return inventory records matching any of the provided SKUs."""
    inventory = _load_json("inventory.json")
    sku_set = {s.upper() for s in skus}
    return [item for item in inventory if item["sku"].upper() in sku_set]


def search_inventory_by_name(keywords: list[str]) -> list[dict[str, Any]]:
    """Fuzzy match inventory items by keywords in their name."""
    inventory = _load_json("inventory.json")
    results = []
    for item in inventory:
        name_lower = item["name"].lower()
        if any(kw.lower() in name_lower for kw in keywords):
            results.append(item)
    return results
