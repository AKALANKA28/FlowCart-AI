# Local Retail Demand and Risk Multi-Agent System

This repository is a complete CTSE Assignment 2 implementation of a locally hosted Multi-Agent System (MAS). It uses LangGraph for orchestration, Ollama-hosted Small Language Models for reasoning, custom Python tools for real-world data interaction, a shared global state, and JSONL observability logs.

## Problem domain

Small retailers usually keep sales CSV files, product catalog data, and customer feedback in separate local files. The system automates a multi-step workflow:

1. understand the user's business question,
2. inspect local input files,
3. compute sales and feedback evidence,
4. identify operational risks,
5. produce an action-oriented markdown report.

## Agent and model assignment

| Agent | Ollama model | Main responsibility | Student contribution placeholder |
|---|---|---|---|
| Coordinator Agent | `gemma2:2b` | Builds a task plan and validates input files | Student 1 |
| Sales Analyst Agent | `qwen2.5:7b` | Computes KPIs and evidence-based recommendations | Student 2 |
| Risk Guardian Agent | `llama3.1:8b` | Detects inventory, refund, demand, and customer sentiment risks | Student 3 |
| Report Writer Agent | `mistral:7b` | Writes the final local markdown report | Student 4 |

The Gemma model is intentionally used as one of the four local models, while the other three agents use stronger local models for analysis, risk reasoning, and report writing. All model names can be changed in `.env`.

## Architecture

```mermaid
flowchart LR
    U[User request] --> C[Coordinator Agent\ngemma2:2b]
    C -->|Global RetailState| A[Sales Analyst Agent\nqwen2.5:7b]
    A -->|KPI and feedback evidence| R[Risk Guardian Agent\nllama3.1:8b]
    R -->|Risk register| W[Report Writer Agent\nmistral:7b]
    W --> O[Markdown report]

    C -. uses .-> T1[inspect_input_bundle tool]
    A -. uses .-> T2[compute_sales_kpis tool]
    R -. uses .-> T3[detect_operational_risks tool]
    W -. uses .-> T4[write_markdown_report tool]

    C --> L[(logs/agent_trace.jsonl)]
    A --> L
    R --> L
    W --> L
```

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env

ollama pull gemma2:2b
ollama pull qwen2.5:7b
ollama pull llama3.1:8b
ollama pull mistral:7b
ollama serve
```

Run the MAS:

```bash
python -m retail_mas.main \
  --orders data/sample_orders.csv \
  --catalog data/product_catalog.json \
  --feedback data/customer_feedback.txt \
  --request "Find top products, revenue risks, and next-week actions."
```

Expected outputs:

- `reports/final_retail_intelligence_report.md`
- `logs/agent_trace.jsonl`

## Evaluation and tests

Run deterministic unit tests:

```bash
pytest -q
```

Run the unified evaluation harness:

```bash
python evaluation/evaluate.py --offline
```

Run with local Ollama integration enabled:

```bash
python evaluation/evaluate.py --with-ollama
```

## Repository map

```text
src/retail_mas/
  agents/          # four agent nodes with prompts/personas
  tools/           # four custom Python tools with type hints and docstrings
  state.py         # shared Global RetailState schema
  graph.py         # LangGraph orchestration
  observability.py # JSONL AgentOps logging
  main.py          # CLI entry point

evaluation/        # unified group testing harness
tests/             # pytest test cases, including each student's agent/tool assertions
data/              # sample local dataset
docs/              # technical report assets and demo script
```
