"""Shared global state passed between LangGraph agents."""

from __future__ import annotations

from typing import Any, TypedDict


class RetailState(TypedDict, total=False):
    """Global MAS state.

    Each node returns a partial update to this dictionary. LangGraph merges the
    updates and passes the resulting state to the next agent, preventing context
    loss between handoffs.
    """

    user_request: str
    orders_path: str
    catalog_path: str
    feedback_path: str
    report_dir: str
    trace_log_path: str
    input_profile: dict[str, Any]
    plan: list[str]
    coordinator_notes: str
    kpi_summary: dict[str, Any]
    analyst_recommendations: list[str]
    risk_summary: dict[str, Any]
    mitigation_actions: list[str]
    report_path: str
    report_metadata: dict[str, Any]
    errors: list[str]
