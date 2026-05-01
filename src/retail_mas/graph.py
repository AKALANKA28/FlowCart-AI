"""LangGraph orchestration for the Local Retail MAS."""

from __future__ import annotations

from retail_mas.agents.coordinator import coordinator_node
from retail_mas.agents.report_writer import report_writer_node
from retail_mas.agents.risk_guardian import risk_guardian_node
from retail_mas.agents.sales_analyst import sales_analyst_node
from retail_mas.state import RetailState


def build_graph():
    """Build and compile the sequential multi-agent LangGraph workflow."""

    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("LangGraph is not installed. Run `pip install -r requirements.txt`.") from exc

    workflow = StateGraph(RetailState)
    workflow.add_node("coordinator", coordinator_node)
    workflow.add_node("sales_analyst", sales_analyst_node)
    workflow.add_node("risk_guardian", risk_guardian_node)
    workflow.add_node("report_writer", report_writer_node)

    workflow.set_entry_point("coordinator")
    workflow.add_edge("coordinator", "sales_analyst")
    workflow.add_edge("sales_analyst", "risk_guardian")
    workflow.add_edge("risk_guardian", "report_writer")
    workflow.add_edge("report_writer", END)

    return workflow.compile()
