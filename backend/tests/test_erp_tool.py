"""Tests for ERP tool (no LLM, no network)."""
from backend.tools.erp_tool import (
    get_inventory_by_skus,
    query_purchase_orders,
    search_inventory_by_name,
)


def test_query_purchase_orders_by_vendor():
    pos = query_purchase_orders("vendor_acme")
    assert len(pos) == 1
    assert pos[0]["po_number"] == "PO-2024-0891"


def test_query_all_purchase_orders():
    pos = query_purchase_orders(None)
    assert len(pos) == 3


def test_get_inventory_by_sku():
    items = get_inventory_by_skus(["ELEC-001", "ELEC-003"])
    skus = [i["sku"] for i in items]
    assert "ELEC-001" in skus
    assert "ELEC-003" in skus


def test_search_inventory_by_name():
    items = search_inventory_by_name(["microchip", "laptop"])
    names = [i["name"].lower() for i in items]
    assert any("microchip" in n or "laptop" in n for n in names)


def test_get_inventory_unknown_sku():
    items = get_inventory_by_skus(["UNKNOWN-999"])
    assert items == []
