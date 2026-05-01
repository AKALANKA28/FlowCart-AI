"""Risk Guardian Agent node."""

from __future__ import annotations

import json
from typing import Any

from retail_mas.config import get_config
from retail_mas.json_utils import extract_json
from retail_mas.llm import invoke_local_model
from retail_mas.observability import log_event
from retail_mas.prompts import RISK_SYSTEM_PROMPT
from retail_mas.state import RetailState
from retail_mas.tools.risk_detection import detect_operational_risks

AGENT_NAME = "RiskGuardianAgent"


def _fallback_mitigations(risk_summary: dict[str, Any]) -> list[str]:
    risks = risk_summary.get("risks", [])
    if not risks:
        return ["Continue monitoring weekly because the deterministic risk detector found no urgent risk."]
    actions: list[str] = []
    for risk in risks[:3]:
        risk_type = risk.get("risk_type")
        product = risk.get("product")
        if risk_type == "stockout":
            actions.append(f"Create an urgent reorder check for {product} and confirm supplier lead time before running promotions.")
        elif risk_type == "returns":
            actions.append(f"Investigate returned orders for {product} and record root causes before the next purchase order.")
        elif risk_type == "negative_feedback":
            actions.append(f"Review recent customer comments for {product} and assign a product owner to resolve the feedback theme.")
        else:
            actions.append(f"Assign {risk.get('owner', 'an owner')} to review {product} risk evidence.")
    return actions


def risk_guardian_node(state: RetailState) -> dict[str, Any]:
    """Detect operational risks and propose mitigation actions."""

    config = get_config()
    log_path = state.get("trace_log_path", config.trace_log_path)
    log_event(log_path, AGENT_NAME, "input", {"kpi_available": bool(state.get("kpi_summary"))})

    risk_summary = detect_operational_risks(state["kpi_summary"], max_risks=8)
    log_event(log_path, AGENT_NAME, "tool_call", {"tool": "detect_operational_risks", "output": risk_summary})

    fallback = {"mitigation_actions": _fallback_mitigations(risk_summary)}
    user_prompt = json.dumps(
        {
            "user_request": state.get("user_request", ""),
            "risk_summary": risk_summary,
            "analyst_recommendations": state.get("analyst_recommendations", []),
        },
        indent=2,
        default=str,
    )
    response = invoke_local_model(
        model_name=config.risk_model,
        system_prompt=RISK_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        config=config,
        fallback_text=json.dumps(fallback),
    )
    parsed = extract_json(response, fallback)
    mitigation_actions = parsed.get("mitigation_actions") if isinstance(parsed, dict) else None
    if not isinstance(mitigation_actions, list) or not all(isinstance(item, str) for item in mitigation_actions):
        mitigation_actions = fallback["mitigation_actions"]

    update = {"risk_summary": risk_summary, "mitigation_actions": mitigation_actions}
    log_event(log_path, AGENT_NAME, "output", update)
    return update
