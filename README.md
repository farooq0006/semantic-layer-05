# Governed Semantic Layer (`semantic-layer-05`)

<p align="center">
  <img src="docs/images/Semantic%20Architect.png" alt="Semantic Layer Architecture" width="100%" />
</p>


[![CI Contract Validation](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml/badge.svg)](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml)
![BigQuery](https://img.shields.io/badge/Warehouse-Google%20BigQuery-4285F4?logo=google-cloud&logoColor=white)
![Dataform](https://img.shields.io/badge/Transformation-Dataform-34A853?logo=google-cloud&logoColor=white)
![FastMCP](https://img.shields.io/badge/Agent%20Control-FastMCP-8430CE?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Gemini%203.5%20Flash%20Lite-1A73E8?logo=google-gemini&logoColor=white)

A vendor-agnostic, governed semantic layer built on **Google Cloud BigQuery** and **Dataform** (Medallion architecture), exposed to AI agents through a modular **FastMCP** control plane with Git-versioned contracts and immutable audit logging.

---

## Solution Architecture (Google Cloud Well-Architected)

![Governed Semantic Layer Architecture](docs/images/Semantic Architect.png)

> See [`docs/architecture.md`](docs/architecture.md) for Mermaid diagrams and [`docs/adr/`](docs/adr/) for Architecture Decision Records.

---

## Architectural Philosophy: BI to AI

Letting LLMs write raw text-to-SQL directly against warehouse tables creates three enterprise risks:
- **Metric Drift:** Different agents calculate "revenue" or "profit margin" with conflicting formulas.
- **Unapproved Joins & Scan Cost:** Difficulty preventing hallucinated joins or arbitrary raw-table scans.
- **Audit Blindness:** No structured, immutable record of which tool ran, when, with what result, and at what latency.

`semantic-layer-05` routes agent queries through a deterministic **FastMCP control plane** that executes allow-listed metrics bound to Dataform-curated Gold marts (`semantic_gold.mart_revenue_summary`), with each tool call logged asynchronously to `semantic_gold.agent_audit_log`.

---

## Data Sources

| Source Type | Source Dataset / Table | Key Entities |
| :--- | :--- | :--- |
| **ERP / Order Core (Structured)** | `bigquery-public-data.thelook_ecommerce` | `orders`, `order_items` |
| **CRM / Catalog (Structured)** | `bigquery-public-data.thelook_ecommerce` | `users`, `products` |
| **Web Telemetry (Semi-Structured)** | `bigquery-public-data.thelook_ecommerce` | `events` |
| **Support Tickets (Unstructured / Raw)** | `semantic_bronze.raw_return_tickets` | Customer return ticket records |

---

## Medallion Pipeline (`semantic-demo-519320`, US)

Managed and compiled with **Dataform** (`dataform/definitions/`):

| Layer | Dataset | Objects |
| :--- | :--- | :--- |
| **Bronze** | `semantic_bronze` | `stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`, `raw_return_tickets` |
| **Silver** | `semantic_silver` | `dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events` |
| **Gold** | `semantic_gold` | `mart_revenue_summary` *(active serving target)*, `mart_customer_funnel`, `agent_audit_log` *(operations table, `CREATE TABLE IF NOT EXISTS`)* |

---

## Governed Metrics (`consumption_metrics.yaml` v2.0.0)

All agent queries target `semantic-demo-519320.semantic_gold.mart_revenue_summary` with allowed dimensions: `category`, `brand`, `country`, `order_date`.

| Metric Name | Formula / Definition |
| :--- | :--- |
| `total_gross_revenue` | `ROUND(SUM(gross_revenue), 2)` — Sum of `sale_price` |
| `total_gross_margin` | `ROUND(SUM(gross_margin), 2)` — Sum of gross margin dollars |
| `gross_margin_pct` | `ROUND((SUM(gross_margin) / NULLIF(SUM(gross_revenue), 0)) * 100, 2)` |
| `total_orders` | `SUM(total_orders)` — Distinct orders |
| `return_rate_pct` | `ROUND((SUM(returned_orders) / NULLIF(SUM(total_orders), 0)) * 100, 2)` |

---

## FastMCP Control Plane, AI Client & Observability

- **Control Plane (`mcp_server.py`, `config.py`):** Modular FastMCP server with environment-driven warehouse targets (`WAREHOUSE_TARGET`: `bigquery`, `snowflake`, `aws`).
- **Semantic Tools:**
  - `ontology_tools.py` — Domain, table, and lineage discovery from `ontology.yaml`.
  - `context_tools.py` — Semantic context and audit sink metadata.
  - `metric_tools.py` — Allow-listed metric lookup (`list_approved_metrics`) and governed SQL execution (`query_governed_metric`).
- **AI Consumption (`test_agent.py`):** Uses `gemini-3.5-flash-lite` via `client.chats.create(...).send_message(...)` with automatic function calling (AFC).
- **Observability & Fallback (`audit_logger.py`):** Reuses a single BigQuery client to run non-blocking `load_table_from_json()` (`WRITE_APPEND`) into `semantic_gold.agent_audit_log` (free-tier compatible), falling back to `.audit_fallback.jsonl` if BigQuery is unavailable.
- **CI/CD (`.github/workflows/ci.yml`):** On every push and PR to `main`, validates `ontology.yaml` and `consumption_metrics.yaml` with PyYAML and compiles the Dataform SQLX project on Node.js 24 (`@dataform/cli@3.4.0`).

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
├── dataform/                          # Bronze / Silver / Gold SQLX definitions
└── docs/
    ├── images/                        # Architecture & observability PNG diagrams
    ├── architecture.md                # Mermaid architecture views
    └── adr/                           # Architecture Decision Records (ADR-001 to 003)
```

---

## Live Audit Evidence (Verified Execution)

Tool executions log metadata directly to `semantic_gold.agent_audit_log`:

| Event Timestamp (UTC) | Tool Name | Status | Latency (ms) |
| :--- | :--- | :--- | :--- |
| `2026-12-31 17:40:48` | `query_governed_metric` | `SUCCESS` | `1315` |
| `2026-12-31 17:40:44` | `query_governed_metric` | `SUCCESS` | `1329` |
| `2026-12-31 17:40:41` | `query_governed_metric` | `SUCCESS` | `1288` |
| `2026-12-31 17:40:37` | `query_governed_metric` | `SUCCESS` | `1691` |
| `2026-12-31 17:40:23` | `list_approved_metrics` | `SUCCESS` | `0` |

---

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
