from __future__ import annotations

from pathlib import Path

import pytest

from retail_mas.tools.input_bundle import inspect_input_bundle
from retail_mas.tools.report_writer import write_markdown_report
from retail_mas.tools.risk_detection import detect_operational_risks
from retail_mas.tools.sales_kpi import compute_sales_kpis

ROOT = Path(__file__).resolve().parents[1]
ORDERS = ROOT / "data" / "sample_orders.csv"
CATALOG = ROOT / "data" / "product_catalog.json"
FEEDBACK = ROOT / "data" / "customer_feedback.txt"


def test_student_1_coordinator_tool_validates_bundle() -> None:
    profile = inspect_input_bundle(str(ORDERS), str(CATALOG), str(FEEDBACK))
    assert profile["validation"]["status"] == "passed"
    assert profile["orders"]["rows"] == 20
    assert "Electronics" in profile["catalog"]["categories"]


def test_student_1_coordinator_tool_rejects_missing_file() -> None:
    with pytest.raises(FileNotFoundError):
        inspect_input_bundle(str(ROOT / "missing.csv"), str(CATALOG), str(FEEDBACK))


def test_student_2_sales_tool_computes_kpis() -> None:
    kpis = compute_sales_kpis(str(ORDERS), str(CATALOG), str(FEEDBACK), top_n=3)
    assert kpis["overall"]["order_count"] == 20
    assert kpis["overall"]["net_revenue"] > 0
    assert len(kpis["top_products"]) == 3
    assert all("return_rate" in product for product in kpis["top_products"])


def test_student_3_risk_tool_detects_stockout_or_return_risk() -> None:
    kpis = compute_sales_kpis(str(ORDERS), str(CATALOG), str(FEEDBACK), top_n=5)
    risks = detect_operational_risks(kpis)
    risk_types = {risk["risk_type"] for risk in risks["risks"]}
    assert risks["risk_count"] >= 1
    assert {"stockout", "returns", "portfolio_returns"} & risk_types


def test_student_4_report_tool_writes_markdown(tmp_path: Path) -> None:
    kpis = compute_sales_kpis(str(ORDERS), str(CATALOG), str(FEEDBACK), top_n=3)
    risks = detect_operational_risks(kpis)
    metadata = write_markdown_report(
        output_dir=str(tmp_path),
        request="Summarize retail risks.",
        plan=["validate", "analyze", "detect", "report"],
        kpi_summary=kpis,
        analyst_recommendations=["Reorder products below reorder level."],
        risk_summary=risks,
        mitigation_actions=["Assign inventory owner to high severity stockout risks."],
        executive_summary="The system found actionable retail evidence from local files.",
    )
    report = Path(metadata["path"])
    assert report.exists()
    content = report.read_text(encoding="utf-8")
    assert "# Local Retail Intelligence Report" in content
    assert "## Risk Register" in content
    assert metadata["sections"] >= 5
