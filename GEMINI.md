# GEMINI.md — `semantic-layer-05` Agent Instructions

This file provides full repository context and formatting rules for coding agents working in `semantic-layer-05`. Read and follow these conventions on every task.

## 1. Project Identity & Stack
- **Repository:** `farooq0006/semantic-layer-05`
- **GCP Project / Region:** `semantic-demo-519320` (`US` multi-region)
- **Core Stack:** Google BigQuery, Dataform SQLX (compiled on Node.js 24 in CI), Git-versioned YAML contracts, FastMCP (Python), Gemini (`gemini-3.5-flash-lite` with Automatic Function Calling), Gradio 6.0 (`app.py`), `pytest`, GitHub Actions (`.github/workflows/ci.yml`).
- **Core Design Principles:**
  1. Zero duplicate ETL for `bigquery-public-data.thelook_ecommerce` (declared in place via Dataform).
  2. AI agent isolation: FastMCP and Gemini cannot query raw source tables; only allow-listed metrics/dimensions in `consumption_metrics.yaml` (`v2.0.0`) run against `semantic_gold.mart_revenue_summary`.
  3. Non-blocking observability: `audit_logger.py` uses `load_table_from_json()` (`WRITE_APPEND`) into `semantic_gold.agent_audit_log` (Dataform `type: "operations"`, `CREATE TABLE IF NOT EXISTS`) and falls back to `.audit_fallback.jsonl` on error.
  4. Never commit API keys, tokens, or `.env` files. Read `GEMINI_API_KEY` and any GitHub tokens from environment variables or GitHub Secrets only.

## 2. Exact Warehouse & Source Inventory (`semantic-demo-519320`, `US`)
- **Sources:**
  - `bigquery-public-data.thelook_ecommerce`: `orders`, `order_items` (ERP/Order Core), `users`, `products` (CRM/Catalog), `events` (Web Telemetry)
  - `raw_return_tickets`: Support ticket records feeding directly into `semantic_silver` (bypasses Bronze `stg_*` views)
- **Bronze (`semantic_bronze` — staging views):** `stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`
- **Silver (`semantic_silver` — conformed layer):** `dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events`
- **Gold (`semantic_gold` — serving & audit):** `mart_revenue_summary` *(active governed target)*, `mart_customer_funnel`, `agent_audit_log`

## 3. Exact Control Plane & Test Inventory
- **Contracts:** `ontology.yaml`, `consumption_metrics.yaml` (`v2.0.0` — 5 metrics: `total_gross_revenue`, `total_gross_margin`, `gross_margin_pct`, `total_orders`, `return_rate_pct`; 4 allowed dimensions: `category`, `brand`, `country`, `order_date`)
- **Python Modules:** `mcp_server.py`, `config.py`, `ontology_tools.py`, `context_tools.py`, `metric_tools.py`, `audit_logger.py`, `app.py`, `test_agent.py`
- **Tests:** `tests/test_contracts.py` (run with `python3 -m pytest -v tests/test_contracts.py` or `pytest` with `pytest.ini` setting `pythonpath = .`)

## 4. Documentation Standard
Every component folder under `components/` (`01-sources-and-ingestion`, `02-medallion-pipeline-dataform`, `03-semantics-and-contracts`, `04-fastmcp-control-plane`, `05-consumption-ui-and-cicd`) must contain a `README.md` with:
1. **Back-links:** `[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)`
2. **Embedded Visuals:** Reference PNGs/SVGs in `docs/images/` using relative paths (`../../docs/images/<name>.png`)
3. **What / Why / How:** Clearly explain what the component does, why it is designed that way, and where inputs/outputs live
4. **HLD & LLD:** High-level flow + low-level object/schema/error matrix
5. **Step-by-Step Build & Verification:** Runnable Cloud Shell commands (`bq`, `python3 -m pytest`, etc.) so a reader can rebuild it from scratch

Root `README.md` keeps the high-level roll-up (`docs/images/master-architecture.png`) and links into `docs/architecture.md`, `docs/lld.md`, `docs/c4-model.md`, `docs/cross-cloud-architecture.md`, and `components/01-` through `05-`.

## 5. Google Theme Visual Rules (`docs/images/*.png`)
Use a bright, clean Google Cloud light theme on a pure white (`#FFFFFF`) background:
- **Primary / Compute / Core:** Google Blue `#4285F4` (light fill `#E8F0FE`)
- **Bronze / Data Staging:** Teal `#00ACC1` (light fill `#E0F7FA`)
- **Support / Tickets / Warnings:** Amber `#FBBC04` (light fill `#FEF7E0`)
- **Success / Gold Serving:** Google Green `#34A853` (light fill `#E6F4EA`)
- **Security / Blocked / Audit Error:** Google Red `#EA4335` (light fill `#FCE8E6`)
- **Borders / Body Text:** Slate Gray `#5F6368`, Dark Text `#202124`
- **Style:** Flat rounded cards, thin crisp borders, zero drop shadows, clean sans-serif typography.

## 6. How to Generate Images (`docs/images/*.png`)
A text-only coding agent cannot paint custom 2K PNGs directly. Use one of these two methods:

### Option A: Render Mermaid/SVG via CLI (Preferred for Version-Controlled Diagrams)
1. Store Mermaid source files under `docs/diagrams/<name>.mmd`.
2. Render high-resolution Google-themed PNGs (2x–3x scale) or SVGs using `@mermaid-js/mermaid-cli` (`mmdc`) with `docs/diagrams/google-theme.json`:
   ```bash
   npx -y @mermaid-js/mermaid-cli \
     -i docs/diagrams/<name>.mmd \
     -o docs/images/<name>.png \
     -c docs/diagrams/google-theme.json \
     -b white \
     -s 2 \
     -w 1920
   ```
3. Commit both the `.mmd` source and the rendered image in `docs/images/`. Never create blank placeholder `.png` files.

### Option B: Call an Image-Generation API (For Presentation-Style 2K Diagrams)
1. Read `GEMINI_API_KEY` from the environment (`os.environ["GEMINI_API_KEY"]`). Never hardcode keys.
2. Call the image-generation API from a Python helper script (`scripts/generate_diagrams.py`) passing the Google light-theme palette, exact labels from Section 2/3, and pure white background.
3. Verify every generated file is a real image (`ls -lh docs/images/*.png` should show KB/MB, never 1–2 bytes) before committing.

## 7. Git Safety Rules
- Always run `git status` and review changed files before committing.
- Never overwrite existing non-empty `.png` files with text or empty placeholders.
- Keep `docs/c4-model.md` (with `.md` extension) and properly close all Mermaid fenced blocks (```` ``` ````) so GitHub renders them cleanly.
