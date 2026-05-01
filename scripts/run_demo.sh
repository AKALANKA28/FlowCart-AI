#!/usr/bin/env bash
set -euo pipefail
python -m retail_mas.main \
  --orders data/sample_orders.csv \
  --catalog data/product_catalog.json \
  --feedback data/customer_feedback.txt \
  --request "Find top products, revenue risks, and next-week actions."
