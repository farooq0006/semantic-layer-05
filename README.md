<div align="center">

# Governed Semantic Layer (`semantic-layer-05`)

**Contract-first Medallion architecture exposed to Gemini agents via FastMCP — zero raw text-to-SQL.**

[![Validate Contracts & SQL](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml/badge.svg)](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml)
![Warehouse](https://img.shields.io/badge/Warehouse-Google%20BigQuery-4285F4?logo=google-cloud&logoColor=white)
![Transformation](https://img.shields.io/badge/Transformation-Dataform-34A853?logo=google-cloud&logoColor=white)
![Agent Control](https://img.shields.io/badge/Agent%20Control-FastMCP-8430CE?logo=python&logoColor=white)
![LLM](https://img.shields.io/badge/LLM-Gemini%203.5%20Flash%20Lite-1A73E8?logo=google-gemini&logoColor=white)

</div>

---

## Solution Architecture (Google Cloud Well-Architected)

<p align="center">
  <img src="docs/images/semantic-architect.png" alt="Governed Semantic Layer Architecture" width="100%" />
</p>

> Deep dive: [`docs/architecture.md`](docs/architecture.md) (BigQuery/Dataform Mermaid & layers) · [`docs/cross-cloud-architecture.md`](docs/cross-cloud-architecture.md) (Snowflake & AWS portability) · [`docs/adr/`](docs/adr/) (Architecture Decision Records)

---

### Architecture Walkthrough (Steps 1–8)

| Step | Component | Details & Key Files |
| :--- | :--- | :--- |
| **1** | **ERP / CRM Tables** | Structured & semi-structured e-commerce source tables from `bigquery-public-data.thelook_ecommerce` (`orders`, `order_items`, `users`, `products`, `events`). |
| **2** | **Support Tickets** | Raw customer return ticket records (`raw_return_tickets`) feeding into the conformed pipeline layer. |
| **3** | **Lane 1 — Dataform Bronze (Staging Views)** | Standardizes raw source schemas and data types in `semantic_bronze` (`stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`). |
| **4** | **Lane 2 — Dataform Silver (Conformed Layer)** | Builds conformed dimensions and facts in `semantic_silver` (`dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events`). |
| **5** | **Lane 3 — Dataform Gold (Serving & Audit)** | Pre-aggregates serving marts (`mart_revenue_summary` for daily revenue/margin/orders/returns, `mart_customer_funnel`) and manages the persistent `agent_audit_log` (`type: "operations"`, `CREATE TABLE IF NOT EXISTS`). |
| **6a** | **Lane 4 — FastMCP Server** | Control plane entrypoint and environment-driven warehouse configuration (`mcp_server.py`, `config.py`). |
| **6b** | **Semantic Tools** | Exposes domain/lineage discovery (`ontology_tools.py`), semantic context (`context_tools.py`), and allow-listed metric SQL execution (`metric_tools.py`). |
| **6c** | **Audit Logger** | Non-blocking batch loader (`audit_logger.py`) that writes `WRITE_APPEND` records to `agent_audit_log`, falling back to `.audit_fallback.jsonl` if BigQuery is unavailable. |
| **7** | **Lane 5 — Gemini Agent** | End-to-end AI consumption layer (`test_agent.py`) running `gemini-3.5-flash-lite` via `chat.send_message()` with Automatic Function Calling (AFC). |
| **8** | **GitHub Actions CI/CD** | Contract-as-code governance validating `ontology.yaml` and `consumption_metrics.yaml` (PyYAML) and compiling Dataform SQLX on Node.js 24 via `.github/workflows/ci.yml`. |

---

## Why Governed Semantics? (BI to AI)

Letting LLMs write raw text-to-SQL directly against warehouse tables creates three enterprise risks:
- **Metric Drift:** Agents calculate "revenue" or "gross margin" with inconsistent formulas.
- **Unapproved Joins & Scan Cost:** Risk of hallucinated joins or arbitrary raw-table scans.
- **Audit Blindness:** No structured, immutable record of tool calls, results, or latency.

`semantic-layer-05` routes agent queries through a deterministic **FastMCP control plane** that executes only allow-listed metrics bound to Dataform-curated Gold marts (`semantic_gold.mart_revenue_summary`), logging every call asynchronously to `semantic_gold.agent_audit_log`.

---

## Data Sources

| Source Type | Source Dataset / Table | Key Entities |
| :--- | :--- | :--- |
| **ERP / Order Core** *(Structured)* | `bigquery-public-data.thelook_ecommerce` | `orders`, `order_items` |
| **CRM / Catalog** *(Structured)* | `bigquery-public-data.thelook_ecommerce` | `users`, `products` |
| **Web Telemetry** *(Semi-Structured)* | `bigquery-public-data.thelook_ecommerce` | `events` |
| **Support Tickets** *(Raw)* | `semantic_bronze.raw_return_tickets` | Customer return ticket records |

---

## Medallion Pipeline (`semantic-demo-519320`, US)

Managed and compiled with **Dataform** (`dataform/definitions/`):

| Layer | Dataset | Objects |
| :--- | :--- | :--- |
| **Bronze** | `semantic_bronze` | `stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`, `raw_return_tickets` |
| **Silver** | `semantic_silver` | `dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events` |
| **Gold** | `semantic_gold` | `mart_revenue_summary` *(active serving target)*, `mart_customer_funnel`, `agent_audit_log` *(`type: "operations"`, `CREATE TABLE IF NOT EXISTS`)* |

---

## Governed Metrics (`consumption_metrics.yaml` v2.0.0)

All agent queries target `semantic-demo-519320.semantic_gold.mart_revenue_summary` with allowed dimensions: `category`, `brand`, `country`, `order_date`.

| Metric | Formula / Definition |
| :--- | :--- |
| `total_gross_revenue` | `ROUND(SUM(gross_revenue), 2)` — Sum of `sale_price` |
| `total_gross_margin` | `ROUND(SUM(gross_margin), 2)` — Sum of gross margin dollars |
| `gross_margin_pct` | `ROUND((SUM(gross_margin) / NULLIF(SUM(gross_revenue), 0)) * 100, 2)` |
| `total_orders` | `SUM(total_orders)` — Distinct orders |
| `return_rate_pct` | `ROUND((SUM(returned_orders) / NULLIF(SUM(total_orders), 0)) * 100, 2)` |

---

## Control Plane, AI Client & CI/CD

| Component | Files | Responsibility |
| :--- | :--- | :--- |
| **FastMCP Server** | `mcp_server.py`, `config.py` | Entrypoint and `WAREHOUSE_TARGET` switching (`bigquery`, `snowflake`, `aws`) |
| **Semantic Tools** | `ontology_tools.py`, `context_tools.py`, `metric_tools.py` | Domain/lineage discovery, semantic context, and allow-listed SQL execution |
| **AI Consumption** | `test_agent.py`, `app.py` | `gemini-3.5-flash-lite` via `client.chats.create(...).send_message(...)` with AFC |
| **Observability** | `audit_logger.py` | Non-blocking `load_table_from_json()` (`WRITE_APPEND`) with `.audit_fallback.jsonl` fallback |
| **CI/CD** | `.github/workflows/ci.yml` | PyYAML contract validation + Dataform compile on Node.js 24 (`@dataform/cli@3.4.0`) |

---

## Repository Structure

```text
semantic-layer-05/
├── README.md                          # Executive brief, architecture, proof, quickstart
├── .github/workflows/ci.yml           # PyYAML contract check + Node 24 Dataform compile
├── ontology.yaml                      # Entities, domains, and lineage contract
├── consumption_metrics.yaml           # v2.0.0 approved metrics -> mart_revenue_summary
├── config.py                          # Environment & warehouse target configuration
├── mcp_server.py                      # FastMCP server entrypoint
├── ontology_tools.py                  # Domain & lineage discovery tools
├── context_tools.py                   # Semantic context & audit sink metadata tools
├── metric_tools.py                    # Deterministic allow-listed SQL execution
├── audit_logger.py                    # Non-blocking BQ batch load + .audit_fallback.jsonl
├── test_agent.py                      # End-to-end Gemini chat AFC demo
├── app.py                             # Application entrypoint
├── dataform/                          # Bronze / Silver / Gold SQLX definitions
└── docs/
    ├── images/
    │   └── semantic-architect.png     # 5-lane Well-Architected diagram (2K)
    ├── architecture.md                # Mermaid architecture views & layer breakdown
    └── adr/                           # Architecture Decision Records (ADR-001 to 003)
```

---

## Live Audit Evidence (Verified Execution)

| Event Timestamp (UTC) | Tool Name | Status | Latency (ms) |
| :--- | :--- | :--- | :--- |
| `2026-12-31 17:40:48` | `query_governed_metric` | `SUCCESS` | `1315` |
| `2026-12-31 17:40:44` | `query_governed_metric` | `SUCCESS` | `1329` |
| `2026-12-31 17:40:41` | `query_governed_metric` | `SUCCESS` | `1288` |
| `2026-12-31 17:40:37` | `query_governed_metric` | `SUCCESS` | `1691` |
| `2026-12-31 17:40:23` | `list_approved_metrics` | `SUCCESS` | `0` |

---


> Live Q&A transcript & matching audit log: [`docs/demo-output.md`](docs/demo-output.md)

## Quickstart

### 1. Materialize Dataform Models
```bash
cd dataform
npx --yes @dataform/cli@3.4.0 init-creds   # location: US, auth: ADC, project: <PROJECT_ID>
npx --yes @dataform/cli@3.4.0 compile
npx --yes @dataform/cli@3.4.0 run
```

### 2. Run the Governed AI Agent
```bash
cd ..
source .venv/bin/activate
export GEMINI_API_KEY="YOUR_API_KEY"
python3 test_agent.py
```

### 3. Verify Audit Logs
```bash
bq query --use_legacy_sql=false '
SELECT event_timestamp, tool_name, status, latency_ms
FROM `semantic-demo-519320.semantic_gold.agent_audit_log`
ORDER BY event_timestamp DESC
LIMIT 10
'
```
