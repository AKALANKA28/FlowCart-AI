"""Report Writer Agent node."""

from __future__ import annotations

import json
from typing import Any

from retail_mas.config import get_config
from retail_mas.json_utils import extract_json
from retail_mas.llm import invoke_local_model
from retail_mas.observability import log_event
from retail_mas.prompts import REPORT_SYSTEM_PROMPT
from retail_mas.state import RetailState
from retail_mas.tools.report_writer import write_markdown_report

AGENT_NAME = "ReportWriterAgent"


def _fallback_summary(state: RetailState) -> str:
    overall = state.get("kpi_summary", {}).get("overall", {})
    risk_summary = state.get("risk_summary", {})
    return (
        f"The system analyzed {overall.get('order_count', 'the available')} local orders with net revenue "
        f"of {overall.get('net_revenue', 'n/a')} and return rate {overall.get('return_rate', 'n/a')}. "
        f"It identified {risk_summary.get('risk_count', 0)} ranked operational risks and generated actions for inventory, returns, and feedback follow-up."
    )


def report_writer_node(state: RetailState) -> dict[str, Any]:
    """Create the final markdown report and update state with report metadata."""

    config = get_config()
    log_path = state.get("trace_log_path", config.trace_log_path)
    log_event(log_path, AGENT_NAME, "input", {"risk_count": state.get("risk_summary", {}).get("risk_count")})

    fallback = {"executive_summary": _fallback_summary(state)}
    user_prompt = json.dumps(
        {
            "user_request": state.get("user_request", ""),
            "plan": state.get("plan", []),
            "kpi_summary": state.get("kpi_summary", {}),
            "analyst_recommendations": state.get("analyst_recommendations", []),
            "risk_summary": state.get("risk_summary", {}),
            "mitigation_actions": state.get("mitigation_actions", []),
        },
        indent=2,
        default=str,
    )
    response = invoke_local_model(
        model_name=config.report_model,
        system_prompt=REPORT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        config=config,
        fallback_text=json.dumps(fallback),
    )
    parsed = extract_json(response, fallback)
    executive_summary = parsed.get("executive_summary") if isinstance(parsed, dict) else None
    if not isinstance(executive_summary, str) or not executive_summary.strip():
        executive_summary = fallback["executive_summary"]

    metadata = write_markdown_report(
        output_dir=state.get("report_dir", "reports"),
        request=state.get("user_request", ""),
        plan=state.get("plan", []),
        kpi_summary=state.get("kpi_summary", {}),
        analyst_recommendations=state.get("analyst_recommendations", []),
        risk_summary=state.get("risk_summary", {}),
        mitigation_actions=state.get("mitigation_actions", []),
        executive_summary=executive_summary,
    )
    log_event(log_path, AGENT_NAME, "tool_call", {"tool": "write_markdown_report", "output": metadata})

    update = {"report_path": metadata["path"], "report_metadata": metadata}
    log_event(log_path, AGENT_NAME, "output", update)
    return update
