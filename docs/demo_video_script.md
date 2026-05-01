# Demo Video Script (4-5 minutes maximum)

## 0:00-0:30 - Introduction
- State the project name: Local Retail Demand and Risk Multi-Agent System.
- Mention that it runs fully locally with Ollama and no paid API keys.
- Show the repository structure.

## 0:30-1:10 - Architecture
- Show the README Mermaid diagram.
- Explain four agents: Coordinator, Sales Analyst, Risk Guardian, Report Writer.
- Mention model mapping: Gemma for Coordinator, Qwen for Analyst, Llama for Risk, Mistral for Report.

## 1:10-2:00 - Tools and state
- Open `src/retail_mas/state.py` and explain the global `RetailState`.
- Open each tool file quickly and show type hints/docstrings.
- Explain that tools read local files, compute KPIs, detect risks, and write reports.

## 2:00-3:20 - Run the system
- Run `ollama serve` if needed.
- Run `scripts/run_demo.sh` or the CLI command in README.
- Show generated `reports/final_retail_intelligence_report.md`.
- Show `logs/agent_trace.jsonl` with agent inputs, tool calls, and outputs.

## 3:20-4:20 - Evaluation
- Run `pytest -q`.
- Run `python evaluation/evaluate.py --offline`.
- Mention that `--with-ollama` runs the full local LLM integration test.

## 4:20-4:50 - Individual contributions
- Show contribution table in the Technical Report.
- Each student briefly states their agent, tool, and test case.
