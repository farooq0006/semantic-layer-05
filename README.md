# Governed Semantic Layer (`semantic-layer-05`)

A vendor-agnostic, governed semantic layer built on **BigQuery** and **Dataform** (Medallion architecture), exposed to AI agents through a modular **FastMCP** control plane with Git-versioned contracts and immutable audit logging.

## Architecture Overview

1. **Governance Contracts (Git):** Business entities, joins, and approved metrics are defined in `ontology.yaml` and `consumption_metrics.yaml`. Every push and pull request to `main` validates YAML syntax and compiles the Dataform SQLX graph via `.github/workflows/ci.yml`.
2. **Medallion Pipeline (Dataform):**
   - `semantic_bronze`: Source declarations, staging views (`stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`), and `raw_return_tickets`.
   - `semantic_silver`: Conformed dimensions (`dim_users`, `dim_products`) and fact tables (`fct_orders`, `fct_order_items`, `fct_web_events`).
   - `semantic_gold`: Business marts (`mart_revenue_summary`, `mart_customer_funnel`) and the persistent audit sink (`agent_audit_log`, managed via `type: "operations"` with `CREATE TABLE IF NOT EXISTS`).
3. **FastMCP Control Plane:** Modular Python tools enforce deterministic metric lookups before LLM responses:
   - `config.py`: Environment and warehouse target configuration
   - `ontology_tools.py`: Domain, table, and lineage discovery
   - `context_tools.py`: Semantic context and audit sink metadata
   - `metric_tools.py`: Approved metric definitions and governed BigQuery execution
   - `audit_logger.py`: Free-tier compatible BigQuery batch load logger (`load_table_from_json`) with local `.audit_fallback.jsonl` fallback
4. **Cross-Cloud Portability:** See [`docs/cross-cloud-architecture.md`](docs/cross-cloud-architecture.md) for mapping this pattern across BigQuery, Snowflake, Databricks, and Fabric.

## Quickstart

### 1. Authenticate & Materialize Dataform Models
```bash
cd dataform
npx --yes @dataform/cli@3.4.0 init-creds   # location: US, auth: ADC, project: <YOUR_PROJECT_ID>
npx --yes @dataform/cli@3.4.0 compile
npx --yes @dataform/cli@3.4.0 run
```
*(Keep `.df-credentials.json` out of version control; it is already listed in `.gitignore`.)*

### 2. Run the End-to-End Agent Demo
```bash
cd ..
source .venv/bin/activate
export GEMINI_API_KEY="YOUR_API_KEY"
python3 test_agent.py
```

### 3. Verify Audit Logs in BigQuery
```bash
bq query --use_legacy_sql=false '
SELECT event_timestamp, tool_name, status, latency_ms
FROM `semantic-demo-519320.semantic_gold.agent_audit_log`
ORDER BY event_timestamp DESC
LIMIT 10
'
```
