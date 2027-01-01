# Component 04: FastMCP Control Plane

[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)

---

## What / Why / How

* **What:** A Python FastMCP server (`FastMCP("SemanticLayerDemo")`) that sits between AI agents and BigQuery, exposing four governed tools:
  * `list_approved_metrics()`
  * `query_governed_metric(metric_name, group_by, limit=10)`
  * `list_domains_and_tables()`
  * `get_semantic_context()`
* **Why:** Eliminates arbitrary LLM-generated text-to-SQL and prevents agents from accessing raw Bronze/Silver tables. Every metric query is validated against `consumption_metrics.yaml` (`v2.0.0`) before BigQuery is ever called, and every tool call is audited without blocking the user response.
* **How:**
  * [`config.py`](../../config.py) centralizes environment-driven targets (`WAREHOUSE_TARGET`, `GCP_PROJECT_ID`, `BQ_GOLD_DATASET`, `BQ_AUDIT_TABLE`, `SOURCE_TABLE`, `ENABLE_BQ_AUDIT`, and `AUDIT_FALLBACK_PATH`).
  * [`metric_tools.py`](../../metric_tools.py) loads `consumption_metrics.yaml` into `CATALOG`, validates `metric_name` and `group_by`, clamps `limit` to `1..100`, and executes parameterized SQL solely against `config.SOURCE_TABLE` (`semantic-demo-519320.semantic_gold.mart_revenue_summary`).
  * [`ontology_tools.py`](../../ontology_tools.py) and [`context_tools.py`](../../context_tools.py) expose domain/lineage metadata and warehouse context.
  * [`audit_logger.py`](../../audit_logger.py) appends structured audit events to `semantic_gold.agent_audit_log` via BigQuery `load_table_from_json()` (`WRITE_APPEND`) and falls back cleanly to `.audit_fallback.jsonl` when offline or on error.

### Inputs & Outputs

| Direction | Artifact / Location | Role |
| :--- | :--- | :--- |
| **Inputs (Contracts)** | [`ontology.yaml`](../../ontology.yaml), [`consumption_metrics.yaml`](../../consumption_metrics.yaml) | Runtime definitions for domains, lineage, approved metrics, SQL expressions, and allowed dimensions. |
| **Inputs (Config)** | Environment variables via [`config.py`](../../config.py) | Sets `WAREHOUSE_TARGET` (default `bigquery`), `GCP_PROJECT_ID` (`semantic-demo-519320`), `BQ_GOLD_DATASET` (`semantic_gold`), `SEMANTIC_SOURCE_TABLE`, and `ENABLE_BQ_AUDIT`. |
| **Inputs (Requests)** | FastMCP clients / Gemini AFC (`test_agent.py`, `app.py`) | Typed tool calls (`list_approved_metrics`, `query_governed_metric`, `list_domains_and_tables`, `get_semantic_context`). |
| **Outputs (Data)** | `semantic-demo-519320.semantic_gold.mart_revenue_summary` | Executes approved aggregations only; returns `{metric, definition, group_by, rows}`. |
| **Outputs (Audit)** | `semantic_gold.agent_audit_log` or `.audit_fallback.jsonl` | Appends JSON event records via `load_table_from_json()` (`WRITE_APPEND`), falling back to local JSONL on error. |

---

## High-Level Design (HLD)

### Control Plane Architecture Flow

```mermaid
flowchart LR
    CLI["AI Clients<br/>app.py / test_agent.py<br/>(Gemini 3.5 Flash-Lite AFC)"]

    subgraph CP["FastMCP Control Plane (Python)"]
        SRV["mcp_server.py<br/>FastMCP('SemanticLayerDemo')"]
        CFG["config.py<br/>Target & Env Settings"]
        ONT["ontology_tools.py<br/>list_domains_and_tables()"]
        CTX["context_tools.py<br/>get_semantic_context()"]
        MET["metric_tools.py<br/>Allow-List Gate & SQL"]
        AUD["audit_logger.py<br/>load_table_from_json()<br/>WRITE_APPEND"]
    end

    YAML["Git Contracts<br/>ontology.yaml<br/>consumption_metrics.yaml"]
    BQ["BigQuery Serving Mart<br/>semantic_gold.mart_revenue_summary"]
    SINK["BigQuery Audit Sink<br/>semantic_gold.agent_audit_log"]
    FB[".audit_fallback.jsonl<br/>Offline Fallback"]

    CLI <-->|"Typed tool calls"| SRV
    SRV --> ONT & CTX & MET
    ONT & CTX & MET --> CFG
    ONT & MET --> YAML
    MET -->|"Approved SQL only"| BQ
    ONT & CTX & MET --> AUD
    AUD -->|"WRITE_APPEND"| SINK
    AUD -.->|"On error / offline"| FB
```

### Multi-Cloud Readiness (`config.py`)

`WAREHOUSE_DIALECTS` in [`config.py`](../../config.py) abstracts warehouse targets (`bigquery`, `snowflake`, `aws`). Live execution in `metric_tools.py` is currently implemented for `bigquery`; other targets raise `NotImplementedError` pointing to [`docs/cross-cloud-architecture.md`](../../docs/cross-cloud-architecture.md).

---

## Low-Level Design (LLD)

### 1. Module & Tool Contract Matrix

| Module | Public Functions / Tools | Behavior & Guardrails |
| :--- | :--- | :--- |
| [`mcp_server.py`](../../mcp_server.py) | `list_approved_metrics()`, `query_governed_metric(metric_name, group_by, limit=10)`, `list_domains_and_tables()`, `get_semantic_context()` | Registers the 4 `@mcp.tool()` endpoints on `FastMCP("SemanticLayerDemo")`; entrypoint calls `mcp.run()`. |
| [`config.py`](../../config.py) | `get_warehouse_info()` | Resolves `WAREHOUSE_TARGET` (default `bigquery`), `GCP_PROJECT_ID` (`semantic-demo-519320`), `BQ_GOLD_DATASET` (`semantic_gold`), `BQ_AUDIT_TABLE`, `SOURCE_TABLE`, `ENABLE_BQ_AUDIT`, and `AUDIT_FALLBACK_PATH` (`.audit_fallback.jsonl`). |
| [`ontology_tools.py`](../../ontology_tools.py) | `load_ontology() -> dict`, `list_domains_and_tables() -> dict` | Safely parses `ontology.yaml` (returns `{}` if missing), measures latency, logs `SUCCESS`/`ERROR` via `audit_logger.py`. |
| [`context_tools.py`](../../context_tools.py) | `get_semantic_context() -> dict` | Returns active warehouse dialect info, contract filenames (`ontology.yaml`, `consumption_metrics.yaml`), and `medallion_layers` (`semantic_bronze`, `semantic_silver`, `semantic_gold`). |
| [`metric_tools.py`](../../metric_tools.py) | `_load_metrics_catalog()`, `_get_bq_client()`, `list_approved_metrics()`, `query_governed_metric(metric_name, group_by, limit=10)` | Validates `metric_name in CATALOG` and `group_by in spec["allowed_dimensions"]` before `_get_bq_client()` is called. Clamps `limit` to `[1, 100]`. Raises `ValueError` on violations and logs `ERROR`. |
| [`audit_logger.py`](../../audit_logger.py) | `_get_bq_client()`, `log_tool_call(...)` | Builds UUID-keyed UTC audit record; writes to BigQuery using `load_table_from_json([record], config.BQ_AUDIT_TABLE, job_config=WRITE_APPEND)`. On any exception (or when `ENABLE_BQ_AUDIT` is false / non-BigQuery target), appends JSONL to `.audit_fallback.jsonl`. |

### 2. Audit Event Payload (`audit_logger.py`)

| Field | Type | Source / Default |
| :--- | :--- | :--- |
| `event_id` | `STRING` | `str(uuid.uuid4())` |
| `event_timestamp` | `TIMESTAMP` (ISO UTC) | `datetime.now(timezone.utc).isoformat()` |
| `tool_name` | `STRING` | Invoked tool name |
| `request_payload` | `STRING` (JSON) | `json.dumps(request_payload, default=str)` |
| `status` | `STRING` | `"SUCCESS"` or `"ERROR"` |
| `latency_ms` | `INT64` | Elapsed wall time via `time.perf_counter()` |
| `prompt_tokens` | `INT64` | Default `0` |
| `completion_tokens` | `INT64` | Default `0` |
| `estimated_cost_usd` | `FLOAT64` | Default `0.0` |
| `error_message` | `STRING` (nullable) | `str(exc)` on failure, else `None` |

### 3. Error Handling & Fallback Matrix

| Condition | Detection Point | Runtime Action | Audit Outcome |
| :--- | :--- | :--- | :--- |
| Unapproved `metric_name` | `metric_tools.py` | Raises `ValueError("Unapproved metric: ...")`; `_get_bq_client()` not called | Logged as `ERROR` |
| Unapproved `group_by` | `metric_tools.py` | Raises `ValueError("Dimension '...' is not allowed for ...")`; `_get_bq_client()` not called | Logged as `ERROR` |
| Out-of-range `limit` | `metric_tools.py` | Clamped safely via `max(1, min(int(limit), 100))` | Executes normally |
| Non-BigQuery `WAREHOUSE_TARGET` | `metric_tools.py` | Raises `NotImplementedError` referencing cross-cloud docs | Logged as `ERROR` |
| BigQuery audit sink error / offline | `audit_logger.py` | Exception caught silently; appends event to `.audit_fallback.jsonl` | Buffered locally |
| `ENABLE_BQ_AUDIT=false` | `audit_logger.py` | Skips BigQuery load job and writes directly to `.audit_fallback.jsonl` | Buffered locally |

---

## Step-by-Step Build & Verification

### 1. Install Dependencies
```bash
pip install -r requirements.txt pytest
```

### 2. Run Guardrail Unit Tests (Verifies Zero BigQuery Calls on Rejection)
```bash
python3 -m pytest -v tests/test_contracts.py
```

### 3. Smoke-Test Local Context & Offline Audit Fallback
```bash
ENABLE_BQ_AUDIT=false python3 -c "
import mcp_server
print('Context:', mcp_server.get_semantic_context())
print('Metrics:', list(mcp_server.list_approved_metrics().keys()))
"
tail -n 2 .audit_fallback.jsonl
```

### 4. Start the FastMCP Server Directly
```bash
python3 mcp_server.py
```

### 5. Verify Audit Records in BigQuery (When Online)
```bash
bq query --use_legacy_sql=false '
SELECT event_timestamp, tool_name, status, latency_ms, error_message
FROM `semantic-demo-519320.semantic_gold.agent_audit_log`
ORDER BY event_timestamp DESC
LIMIT 10;
'
```

---

**← Previous Stage:** [Component 03: Semantics & Contracts](../03-semantics-and-contracts/README.md) · **Next Stage →** [Component 05: Consumption UI & CI/CD](../05-consumption-ui-and-cicd/README.md)
