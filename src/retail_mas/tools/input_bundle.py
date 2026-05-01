"""Input inspection tool for the Coordinator Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

_ALLOWED_SUFFIXES = {".csv", ".json", ".txt"}
_MAX_FILE_BYTES = 5_000_000


def _validate_local_file(path_value: str, expected_suffix: str) -> Path:
    path = Path(path_value)
    if not path.exists():
        raise FileNotFoundError(f"Required input file does not exist: {path}")
    if not path.is_file():
        raise ValueError(f"Expected a file, not a directory: {path}")
    if path.suffix.lower() not in _ALLOWED_SUFFIXES:
        raise ValueError(f"Unsupported file type for {path}. Allowed: {_ALLOWED_SUFFIXES}")
    if path.suffix.lower() != expected_suffix:
        raise ValueError(f"Expected a {expected_suffix} file but received {path}")
    if path.stat().st_size > _MAX_FILE_BYTES:
        raise ValueError(f"Input file is too large for local demo mode: {path}")
    return path


def inspect_input_bundle(orders_path: str, catalog_path: str, feedback_path: str) -> dict[str, Any]:
    """Inspect local retail input files before downstream processing.

    This tool gives the Coordinator Agent grounded knowledge about the available
    local data without relying on LLM memory.

    Args:
        orders_path: Path to the orders CSV file.
        catalog_path: Path to the product catalog JSON file.
        feedback_path: Path to the customer feedback text file.

    Returns:
        A dictionary containing file metadata, row counts, schema details,
        and a small feedback preview.

    Raises:
        FileNotFoundError: If any required file is missing.
        ValueError: If a file has an unexpected type, size, or schema.
    """

    orders_file = _validate_local_file(orders_path, ".csv")
    catalog_file = _validate_local_file(catalog_path, ".json")
    feedback_file = _validate_local_file(feedback_path, ".txt")

    orders = pd.read_csv(orders_file)
    required_order_columns = {"order_id", "date", "product_id", "quantity", "unit_price", "returned", "channel"}
    missing_order_columns = sorted(required_order_columns - set(orders.columns))
    if missing_order_columns:
        raise ValueError(f"Orders CSV missing required columns: {missing_order_columns}")

    try:
        catalog_data = json.loads(catalog_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Product catalog is not valid JSON: {catalog_file}") from exc
    if not isinstance(catalog_data, list):
        raise ValueError("Product catalog JSON must be a list of product objects")
    if not catalog_data:
        raise ValueError("Product catalog is empty")

    catalog_ids = {str(item.get("product_id")) for item in catalog_data if isinstance(item, dict)}
    order_ids = {str(product_id) for product_id in orders["product_id"].dropna().unique()}
    missing_catalog_ids = sorted(order_ids - catalog_ids)
    if missing_catalog_ids:
        raise ValueError(f"Catalog missing product IDs present in orders: {missing_catalog_ids}")

    feedback_lines = [line.strip() for line in feedback_file.read_text(encoding="utf-8").splitlines() if line.strip()]

    return {
        "orders": {
            "path": str(orders_file),
            "rows": int(len(orders)),
            "columns": list(orders.columns),
            "date_min": str(orders["date"].min()),
            "date_max": str(orders["date"].max()),
        },
        "catalog": {
            "path": str(catalog_file),
            "products": int(len(catalog_data)),
            "categories": sorted({str(item.get("category", "Unknown")) for item in catalog_data if isinstance(item, dict)}),
        },
        "feedback": {
            "path": str(feedback_file),
            "lines": len(feedback_lines),
            "preview": feedback_lines[:3],
        },
        "validation": {
            "status": "passed",
            "message": "All files are present, schema-valid, and locally readable.",
        },
    }
