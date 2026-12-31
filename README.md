# Governed Semantic Layer (`semantic-layer-05`)

[![CI Contract Validation](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml/badge.svg)](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml)
![BigQuery](https://img.shields.io/badge/Warehouse-Google%20BigQuery-4285F4?logo=google-cloud&logoColor=white)
![Dataform](https://img.shields.io/badge/Transformation-Dataform-34A853?logo=google-cloud&logoColor=white)
![FastMCP](https://img.shields.io/badge/Agent%20Control-FastMCP-8430CE?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Gemini%203.5%20Flash%20Lite-1A73E8?logo=google-gemini&logoColor=white)

A vendor-agnostic, governed semantic layer built on **Google Cloud BigQuery** and **Dataform** (Medallion architecture), exposed to AI agents through a modular **FastMCP** control plane with Git-versioned contracts and immutable audit logging.

---

## Solution Architecture (Google Cloud Well-Architected)

![Governed Semantic Layer Architecture](docs/images/architecture-well-architected.png)

---

## Architectural Philosophy: BI to AI

Letting LLMs write raw text-to-SQL directly against raw warehouse tables introduces significant risks for enterprise decision-making:
- **Metric Drift:** Different agents calculate "revenue" or "profit margin" with conflicting formulas.
- **Security & Hallucinated Joins:** Difficulty preventing arbitrary table scans or unapproved entity joins.
- **Audit Blindness:** Lack of structured, immutable records of what tool took which action, when, and at what cost.

`semantic-layer-05` addresses this by routing agent queries through a deterministic **FastMCP control plane** that executes allow-listed metrics bound to Dataform-curated Gold marts (`mart_revenue_summary`), with each call logged asynchronously to an immutable audit table.

---

## Core Components

1. **Governance Contracts (GitOps):** Business entities, joins, and approved metrics are defined in `ontology.yaml` and `consumption_metrics.yaml` (v2.0.0). Every push/PR to `main` validates YAML syntax and compiles the Dataform SQLX graph via `.github/workflows/ci.yml` on Node 24.
2. **Medallion Pipeline (Dataform):**
   - `semantic_bronze`: Source declarations, staging views (`stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`), and `raw_return_tickets`.
   - `semantic_silver`: Conformed dimensions (`dim_users`, `dim_products`) and fact tables (`fct_orders`, `fct_order_items`, `fct_web_events`).
   - `semantic_gold`: Business marts (`mart_revenue_summary`, `mart_customer_funnel`) and persistent audit sink (`agent_audit_log`, managed via `type: "operations"` with `CREATE TABLE IF NOT EXISTS`).
3. **FastMCP Control Plane (Python):**
   - `config.py` — Environment and warehouse target switching (`bigquery`, `snowflake`, `aws`).
   - `ontology_tools.py` — Domain, table, and lineage discovery.
   - `context_tools.py` — Semantic context and audit sink metadata.
   - `metric_tools.py` — Approved metric definitions and governed execution against `mart_revenue_summary`.
   - `audit_logger.py` — Non-blocking BigQuery batch load logger (`load_table_from_json`) with local `.audit_fallback.jsonl` fallback.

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

### 3. Verify Audits
```bash
bq query --use_legacy_sql=false '
SELECT event_timestamp, tool_name, status, latency_ms
FROM `semantic-demo-519320.semantic_gold.agent_audit_log`
ORDER BY event_timestamp DESC LIMIT 5
'
```
