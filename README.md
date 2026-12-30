# 5-Layer Semantic Layer Demo (BigQuery + FastMCP + Gemini)

A lightweight, vendor-agnostic reference implementation of an AI-ready semantic layer. Business metrics are defined in version-controlled YAML (`consumption_metrics.yaml`) and exposed through allowlisted **FastMCP** tools backed by **BigQuery**, preventing an LLM from writing raw SQL or hallucinating metric definitions.

## Architecture
- **Data / Enrichment Layer:** BigQuery table `semantic_demo.v_sales_enriched`
- **Consumption / Semantic Layer:** `consumption_metrics.yaml` (`total_net_revenue`, `avg_fulfillment_hours`, `product_profit_margin_pct`)
- **Tool Control Plane:** `mcp_server.py` (enforces metric and dimension allowlists)
- **Agent Layer:** `test_agent.py` (Gemini 3.5 Flash-Lite calling governed MCP tools)
- **UI Layer:** `app.py` (Gradio web interface on port `8080`)

## Sample Verified Output
| Category | Brand | Total Net Revenue | Profit Margin (%) |
| :--- | :--- | :--- | :--- |
| **Footwear** | BrandB | $200.00 | 38.57% |
| **Apparel** | BrandA | $120.00 | 38.10% |

## Quick Start
1. Copy `.env.example` to `.env` and add your Gemini API key.
2. Activate the virtual environment and install dependencies: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. Load `.env` and run: `set -a && source .env && set +a && python3 test_agent.py` (or `python3 app.py`)

## Architecture & Diagrams
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the **Enterprise Technical Architecture**, **Governance Decision Flow**, and **Production Scale-Out Blueprint** Mermaid diagrams.
