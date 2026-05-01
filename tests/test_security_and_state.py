from __future__ import annotations

from pathlib import Path

import pytest

from retail_mas.state import RetailState
from retail_mas.tools.input_bundle import inspect_input_bundle
from retail_mas.tools.risk_detection import detect_operational_risks


def test_global_state_schema_allows_agent_handoffs() -> None:
    state: RetailState = {
        "user_request": "test",
        "orders_path": "data/sample_orders.csv",
        "catalog_path": "data/product_catalog.json",
        "feedback_path": "data/customer_feedback.txt",
        "plan": ["a", "b"],
        "kpi_summary": {"overall": {"order_count": 1}, "all_products": []},
    }
    assert state["plan"] == ["a", "b"]
    assert state["kpi_summary"]["overall"]["order_count"] == 1


def test_input_tool_rejects_wrong_extension(tmp_path: Path) -> None:
    bad_orders = tmp_path / "orders.exe"
    bad_orders.write_text("not a csv", encoding="utf-8")
    with pytest.raises(ValueError):
        inspect_input_bundle(str(bad_orders), "data/product_catalog.json", "data/customer_feedback.txt")


def test_risk_tool_rejects_malformed_kpi_summary() -> None:
    with pytest.raises(ValueError):
        detect_operational_risks({"overall": {}})
