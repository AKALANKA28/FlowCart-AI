"""Unified evaluation harness for the Local Retail MAS.

Each student contributes assertions for their own agent/tool, while this file
runs them together and writes one group-level result file.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from retail_mas.tools.input_bundle import inspect_input_bundle
from retail_mas.tools.report_writer import write_markdown_report
from retail_mas.tools.risk_detection import detect_operational_risks
from retail_mas.tools.sales_kpi import compute_sales_kpis

ORDERS = ROOT / "data" / "sample_orders.csv"
CATALOG = ROOT / "data" / "product_catalog.json"
FEEDBACK = ROOT / "data" / "customer_feedback.txt"
RESULT_PATH = ROOT / "evaluation" / "evaluation_results.json"


def _assert(condition: bool, message: str) -> dict[str, Any]:
    return {"passed": bool(condition), "message": message}


def run_offline_evaluation() -> dict[str, Any]:
    """Run deterministic evaluation without requiring Ollama."""

    results: dict[str, Any] = {"mode": "offline", "checks": []}

    profile = inspect_input_bundle(str(ORDERS), str(CATALOG), str(FEEDBACK))
    results["checks"].append(_assert(profile["validation"]["status"] == "passed", "Student 1 input validation passed"))
    results["checks"].append(_assert(profile["orders"]["rows"] == 20, "Student 1 sees all sample order rows"))

    kpis = compute_sales_kpis(str(ORDERS), str(CATALOG), str(FEEDBACK), top_n=5)
    results["checks"].append(_assert(kpis["overall"]["net_revenue"] > 0, "Student 2 KPI revenue is positive"))
    results["checks"].append(_assert(len(kpis["top_products"]) == 5, "Student 2 returns exactly five top products"))

    risks = detect_operational_risks(kpis)
    results["checks"].append(_assert(risks["risk_count"] > 0, "Student 3 risk register is not empty"))
    results["checks"].append(
        _assert(
            all(risk["severity"] in {"high", "medium", "low"} for risk in risks["risks"]),
            "Student 3 risk severities are valid labels",
        )
    )

    metadata = write_markdown_report(
        output_dir=str(ROOT / "reports"),
        request="Evaluation run",
        plan=["validate", "analyze", "detect", "report"],
        kpi_summary=kpis,
        analyst_recommendations=["Use evidence-based replenishment."],
        risk_summary=risks,
        mitigation_actions=["Review the highest severity risk first."],
        executive_summary="Offline evaluation generated a valid report from deterministic evidence.",
        filename="evaluation_report.md",
    )
    report_text = Path(metadata["path"]).read_text(encoding="utf-8")
    results["checks"].append(_assert("## Risk Register" in report_text, "Student 4 report contains risk register"))
    results["checks"].append(_assert("Organic Snack Pack" in report_text or "Smart Desk Lamp" in report_text, "Student 4 report includes grounded product names"))

    results["passed"] = all(item["passed"] for item in results["checks"])
    return results


def run_ollama_integration() -> dict[str, Any]:
    """Run full MAS graph with local Ollama models enabled."""

    env = os.environ.copy()
    env["ALLOW_LLM_FALLBACK"] = "false"
    command = [
        sys.executable,
        "-m",
        "retail_mas.main",
        "--orders",
        str(ORDERS),
        "--catalog",
        str(CATALOG),
        "--feedback",
        str(FEEDBACK),
        "--report-dir",
        str(ROOT / "reports"),
        "--trace-log",
        str(ROOT / "logs" / "evaluation_agent_trace.jsonl"),
        "--request",
        "Find top products, revenue risks, and next-week actions.",
    ]
    completed = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    report_path = ROOT / "reports" / "final_retail_intelligence_report.md"
    checks = [
        _assert(completed.returncode == 0, "Full LangGraph + Ollama run exits successfully"),
        _assert(report_path.exists(), "Full run creates final markdown report"),
        _assert((ROOT / "logs" / "evaluation_agent_trace.jsonl").exists(), "Full run creates AgentOps trace log"),
    ]
    return {
        "mode": "ollama",
        "passed": all(check["passed"] for check in checks),
        "checks": checks,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Local Retail MAS.")
    parser.add_argument("--offline", action="store_true", help="Run deterministic offline evaluation")
    parser.add_argument("--with-ollama", action="store_true", help="Run full local Ollama integration evaluation")
    args = parser.parse_args()

    if not args.offline and not args.with_ollama:
        args.offline = True

    results = []
    if args.offline:
        results.append(run_offline_evaluation())
    if args.with_ollama:
        results.append(run_ollama_integration())

    RESULT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0 if all(result.get("passed") for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
