"""Sales Analyst Agent node."""

from __future__ import annotations

import json
from typing import Any

from retail_mas.config import get_config
from retail_mas.json_utils import extract_json
from retail_mas.llm import invoke_local_model
from retail_mas.observability import log_event
from retail_mas.prompts import ANALYST_SYSTEM_PROMPT
from retail_mas.state import RetailState
from retail_mas.tools.sales_kpi import compute_sales_kpis

AGENT_NAME = "SalesAnalystAgent"


def _fallback_recommendations(kpi_summary: dict[str, Any]) -> list[str]:
    top_products = kpi_summary.get("top_products", [])
    recommendations: list[str] = []
    if top_products:
        leader = top_products[0]
        recommendations.append(
            f"Prioritize replenishment and promotion planning around {leader.get('name')} because it leads the current net revenue ranking."
        )
    reorder_products = [p for p in kpi_summary.get("all_products", []) if p.get("needs_reorder")]
    if reorder_products:
        names = ", ".join(str(p.get("name")) for p in reorder_products[:3])
        recommendations.append(f"Review reorder quantities for products already at or below reorder level: {names}.")
    if kpi_summary.get("overall", {}).get("return_rate", 0) > 0:
        recommendations.append("Audit returned orders and compare return reasons against feedback themes before the next replenishment cycle.")
    return recommendations or ["Maintain weekly KPI monitoring because no urgent deterministic action was detected."]


def sales_analyst_node(state: RetailState) -> dict[str, Any]:
    """Compute grounded KPIs and generate evidence-based recommendations."""

    config = get_config()
    log_path = state.get("trace_log_path", config.trace_log_path)
    log_event(log_path, AGENT_NAME, "input", {"plan": state.get("plan", [])})

    kpi_summary = compute_sales_kpis(
        orders_path=state["orders_path"],
        catalog_path=state["catalog_path"],
        feedback_path=state["feedback_path"],
        top_n=5,
    )
    log_event(log_path, AGENT_NAME, "tool_call", {"tool": "compute_sales_kpis", "output": kpi_summary})

    fallback = {"recommendations": _fallback_recommendations(kpi_summary)}
    user_prompt = json.dumps(
        {
            "user_request": state.get("user_request", ""),
            "coordinator_notes": state.get("coordinator_notes", ""),
            "kpi_summary": kpi_summary,
        },
        indent=2,
        default=str,
    )
    response = invoke_local_model(
        model_name=config.analyst_model,
        system_prompt=ANALYST_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        config=config,
        fallback_text=json.dumps(fallback),
    )
    parsed = extract_json(response, fallback)
    recommendations = parsed.get("recommendations") if isinstance(parsed, dict) else None
    if not isinstance(recommendations, list) or not all(isinstance(item, str) for item in recommendations):
        recommendations = fallback["recommendations"]

    update = {"kpi_summary": kpi_summary, "analyst_recommendations": recommendations}
    log_event(log_path, AGENT_NAME, "output", update)
    return update
