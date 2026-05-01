"""Coordinator Agent node."""

from __future__ import annotations

import json
from typing import Any

from retail_mas.config import get_config
from retail_mas.json_utils import extract_json
from retail_mas.llm import invoke_local_model
from retail_mas.observability import log_event
from retail_mas.prompts import COORDINATOR_SYSTEM_PROMPT
from retail_mas.state import RetailState
from retail_mas.tools.input_bundle import inspect_input_bundle

AGENT_NAME = "CoordinatorAgent"


def coordinator_node(state: RetailState) -> dict[str, Any]:
    """Validate local inputs, create a plan, and update shared state."""

    config = get_config()
    log_path = state.get("trace_log_path", config.trace_log_path)
    log_event(log_path, AGENT_NAME, "input", {"user_request": state.get("user_request")})

    profile = inspect_input_bundle(
        orders_path=state["orders_path"],
        catalog_path=state["catalog_path"],
        feedback_path=state["feedback_path"],
    )
    log_event(log_path, AGENT_NAME, "tool_call", {"tool": "inspect_input_bundle", "output": profile})

    fallback = {
        "plan": [
            "Validate local orders, catalog, and feedback files.",
            "Compute revenue, top products, returns, channel, stock, and feedback KPIs.",
            "Detect stockout, return, and customer feedback risks from the KPI evidence.",
            "Write a concise markdown report with recommended next actions.",
        ],
        "handoff_notes": "Inputs are validated. Sales Analyst should use deterministic KPI tools and avoid unsupported assumptions.",
    }
    user_prompt = json.dumps(
        {"user_request": state.get("user_request", ""), "input_profile": profile},
        indent=2,
        default=str,
    )
    response = invoke_local_model(
        model_name=config.coordinator_model,
        system_prompt=COORDINATOR_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        config=config,
        fallback_text=json.dumps(fallback),
    )
    parsed = extract_json(response, fallback)
    plan = parsed.get("plan") if isinstance(parsed, dict) else None
    if not isinstance(plan, list) or not all(isinstance(item, str) for item in plan):
        plan = fallback["plan"]
    handoff_notes = parsed.get("handoff_notes", fallback["handoff_notes"]) if isinstance(parsed, dict) else fallback["handoff_notes"]

    update = {"input_profile": profile, "plan": plan, "coordinator_notes": str(handoff_notes)}
    log_event(log_path, AGENT_NAME, "output", update)
    return update
