"""Sales KPI analysis tool for the Sales Analyst Agent."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

_POSITIVE_WORDS = {"praised", "durable", "lightweight", "fresh", "good", "premium", "like", "positive", "quiet", "quality"}
_NEGATIVE_WORDS = {"complained", "delayed", "complaints", "refund", "frustration", "expensive", "bad", "broken", "late"}


def _load_catalog(catalog_path: str) -> pd.DataFrame:
    path = Path(catalog_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    catalog = pd.DataFrame(data)
    required = {"product_id", "name", "category", "stock_on_hand", "reorder_level", "supplier_lead_days"}
    missing = required - set(catalog.columns)
    if missing:
        raise ValueError(f"Catalog missing required fields: {sorted(missing)}")
    return catalog


def _keyword_counts(text: str) -> dict[str, int]:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    counts = Counter(words)
    return {
        "positive_mentions": int(sum(counts[word] for word in _POSITIVE_WORDS)),
        "negative_mentions": int(sum(counts[word] for word in _NEGATIVE_WORDS)),
    }


def compute_sales_kpis(
    orders_path: str,
    catalog_path: str,
    feedback_path: str,
    top_n: int = 5,
) -> dict[str, Any]:
    """Compute revenue, product, return, stock, and feedback KPIs from local files.

    Args:
        orders_path: Path to the orders CSV file.
        catalog_path: Path to the product catalog JSON file.
        feedback_path: Path to the customer feedback text file.
        top_n: Maximum number of top products to return.

    Returns:
        Dictionary of deterministic KPI evidence for downstream agents.

    Raises:
        ValueError: If input data is empty or malformed.
    """

    if top_n < 1:
        raise ValueError("top_n must be at least 1")

    orders = pd.read_csv(orders_path)
    if orders.empty:
        raise ValueError("Orders data is empty")
    catalog = _load_catalog(catalog_path)
    feedback_text = Path(feedback_path).read_text(encoding="utf-8")

    orders = orders.copy()
    orders["quantity"] = pd.to_numeric(orders["quantity"], errors="raise")
    orders["unit_price"] = pd.to_numeric(orders["unit_price"], errors="raise")
    orders["returned_bool"] = orders["returned"].astype(str).str.lower().isin({"true", "1", "yes", "y"})
    orders["gross_revenue"] = orders["quantity"] * orders["unit_price"]
    orders["net_revenue"] = orders["gross_revenue"].where(~orders["returned_bool"], 0.0)

    merged = orders.merge(catalog, on="product_id", how="left", validate="many_to_one")
    if merged["name"].isna().any():
        missing = sorted(merged.loc[merged["name"].isna(), "product_id"].astype(str).unique())
        raise ValueError(f"Orders reference product IDs not found in catalog: {missing}")

    product_group = (
        merged.groupby(["product_id", "name", "category"], as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            orders=("order_id", "count"),
            gross_revenue=("gross_revenue", "sum"),
            net_revenue=("net_revenue", "sum"),
            returns=("returned_bool", "sum"),
            stock_on_hand=("stock_on_hand", "first"),
            reorder_level=("reorder_level", "first"),
            supplier_lead_days=("supplier_lead_days", "first"),
        )
        .sort_values(["net_revenue", "units_sold"], ascending=[False, False])
    )
    product_group["return_rate"] = (product_group["returns"] / product_group["orders"]).round(3)
    product_group["needs_reorder"] = product_group["stock_on_hand"] <= product_group["reorder_level"]

    channel_breakdown = (
        merged.groupby("channel", as_index=False)
        .agg(orders=("order_id", "count"), net_revenue=("net_revenue", "sum"), returns=("returned_bool", "sum"))
        .sort_values("net_revenue", ascending=False)
    )

    feedback_global = _keyword_counts(feedback_text)
    per_product_feedback: list[dict[str, Any]] = []
    feedback_lower = feedback_text.lower()
    for _, row in catalog.iterrows():
        name = str(row["name"])
        name_lower = name.lower()
        related_lines = [line for line in feedback_text.splitlines() if name_lower in line.lower()]
        related_text = "\n".join(related_lines)
        counts = _keyword_counts(related_text)
        if related_lines:
            per_product_feedback.append(
                {
                    "product_id": str(row["product_id"]),
                    "name": name,
                    "mentions": int(feedback_lower.count(name_lower)),
                    "positive_mentions": counts["positive_mentions"],
                    "negative_mentions": counts["negative_mentions"],
                    "sample": related_lines[:2],
                }
            )

    return {
        "overall": {
            "order_count": int(len(orders)),
            "total_units": int(orders["quantity"].sum()),
            "gross_revenue": round(float(orders["gross_revenue"].sum()), 2),
            "net_revenue": round(float(orders["net_revenue"].sum()), 2),
            "return_count": int(orders["returned_bool"].sum()),
            "return_rate": round(float(orders["returned_bool"].mean()), 3),
            "date_min": str(orders["date"].min()),
            "date_max": str(orders["date"].max()),
        },
        "top_products": product_group.head(top_n).round(2).to_dict(orient="records"),
        "all_products": product_group.round(2).to_dict(orient="records"),
        "channel_breakdown": channel_breakdown.round(2).to_dict(orient="records"),
        "feedback_summary": {
            **feedback_global,
            "per_product": per_product_feedback,
        },
    }
