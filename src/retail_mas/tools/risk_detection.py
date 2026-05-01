"""Operational risk detection tool for the Risk Guardian Agent."""

from __future__ import annotations

from typing import Any, Mapping


def detect_operational_risks(kpi_summary: Mapping[str, Any], max_risks: int = 8) -> dict[str, Any]:
    """Detect operational risks from deterministic KPI evidence.

    Args:
        kpi_summary: Output of `compute_sales_kpis`.
        max_risks: Maximum number of ranked risks to return.

    Returns:
        A risk register with severity, evidence, and recommended owner.

    Raises:
        ValueError: If required KPI sections are missing.
    """

    if max_risks < 1:
        raise ValueError("max_risks must be at least 1")
    if "overall" not in kpi_summary or "all_products" not in kpi_summary:
        raise ValueError("kpi_summary must contain `overall` and `all_products` sections")

    risks: list[dict[str, Any]] = []
    overall = dict(kpi_summary["overall"])
    products = list(kpi_summary.get("all_products", []))
    feedback_products = {
        item.get("name"): item for item in kpi_summary.get("feedback_summary", {}).get("per_product", [])
    }

    for product in products:
        name = str(product.get("name", "Unknown product"))
        stock = int(product.get("stock_on_hand", 0))
        reorder_level = int(product.get("reorder_level", 0))
        units_sold = int(product.get("units_sold", 0))
        lead_days = int(product.get("supplier_lead_days", 0))
        return_rate = float(product.get("return_rate", 0.0))
        net_revenue = float(product.get("net_revenue", 0.0))

        if stock <= reorder_level:
            severity = "high" if units_sold >= stock or lead_days >= 10 else "medium"
            risks.append(
                {
                    "risk_type": "stockout",
                    "product": name,
                    "severity": severity,
                    "evidence": f"Stock {stock} is at/below reorder level {reorder_level}; units sold {units_sold}; lead time {lead_days} days.",
                    "owner": "Inventory Manager",
                }
            )

        if return_rate >= 0.25:
            severity = "high" if return_rate >= 0.4 or net_revenue >= 150 else "medium"
            risks.append(
                {
                    "risk_type": "returns",
                    "product": name,
                    "severity": severity,
                    "evidence": f"Return rate is {return_rate:.1%} across {int(product.get('orders', 0))} orders.",
                    "owner": "Customer Support Lead",
                }
            )

        feedback = feedback_products.get(name)
        if feedback and int(feedback.get("negative_mentions", 0)) > int(feedback.get("positive_mentions", 0)):
            risks.append(
                {
                    "risk_type": "negative_feedback",
                    "product": name,
                    "severity": "medium",
                    "evidence": f"Feedback has {feedback.get('negative_mentions')} negative keyword mentions and {feedback.get('positive_mentions')} positive mentions.",
                    "owner": "Product Owner",
                }
            )

    if float(overall.get("return_rate", 0.0)) >= 0.15:
        risks.append(
            {
                "risk_type": "portfolio_returns",
                "product": "All products",
                "severity": "medium",
                "evidence": f"Overall return rate is {float(overall.get('return_rate', 0.0)):.1%}.",
                "owner": "Operations Manager",
            }
        )

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    risks = sorted(risks, key=lambda item: (severity_rank.get(str(item.get("severity")), 3), str(item.get("product"))))
    ranked = risks[:max_risks]

    return {
        "risk_count": len(ranked),
        "highest_severity": ranked[0]["severity"] if ranked else "none",
        "risks": ranked,
    }
