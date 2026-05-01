"""CLI entry point for the local multi-agent system."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from retail_mas.config import get_config
from retail_mas.graph import build_graph
from retail_mas.state import RetailState


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Local Retail Multi-Agent System.")
    parser.add_argument("--orders", default="data/sample_orders.csv", help="Path to orders CSV")
    parser.add_argument("--catalog", default="data/product_catalog.json", help="Path to product catalog JSON")
    parser.add_argument("--feedback", default="data/customer_feedback.txt", help="Path to customer feedback text")
    parser.add_argument("--report-dir", default="reports", help="Directory for generated report")
    parser.add_argument("--trace-log", default=None, help="JSONL trace file path")
    parser.add_argument(
        "--request",
        default="Find top products, revenue risks, and next-week actions.",
        help="Business request for the agent team",
    )
    parser.add_argument(
        "--offline-fallback",
        action="store_true",
        help="Use deterministic fallback outputs instead of invoking Ollama. For tests only, not the final demo.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.offline_fallback:
        os.environ["ALLOW_LLM_FALLBACK"] = "true"

    config = get_config()
    trace_log = args.trace_log or config.trace_log_path
    Path(trace_log).parent.mkdir(parents=True, exist_ok=True)

    state: RetailState = {
        "user_request": args.request,
        "orders_path": args.orders,
        "catalog_path": args.catalog,
        "feedback_path": args.feedback,
        "report_dir": args.report_dir,
        "trace_log_path": trace_log,
        "errors": [],
    }

    graph = build_graph()
    final_state: dict[str, Any] = graph.invoke(state)
    print(json.dumps({"report_path": final_state.get("report_path"), "trace_log": trace_log}, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
