# Low-Level Design (LLD): `semantic-layer-05`

[← Back to Main Repository](../README.md) · [Architecture Overview](architecture.md) · [C4 Model](c4-model.md)

## Visual Overview

![End-to-End Request Sequence Diagram](images/lld-sequence-diagram.png)

---

## 1. Interactive Sequence Diagram (Happy Path vs. Guardrail Rejection)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Gradio UI (app.py) / CLI (test_agent.py)
    participant LLM as Gemini 3.5 Flash-Lite (AFC)
    participant MCP as FastMCP Server (mcp_server.py)
    participant Metrics as metric_tools.py
    participant Contract as consumption_metrics.yaml (v2.0.0)
    participant BQ as BigQuery (semantic_gold.mart_revenue_summary)
    participant Audit as audit_logger.py
    participant Sink as agent_audit_log / .audit_fallback.jsonl

    User->>UI: Submit business question
    UI->>LLM: chat.send_message(prompt)
    LLM->>MCP: list_approved_metrics()
    MCP->>Metrics: list_approved_metrics()
    Metrics->>Contract: Read allow-listed metrics & dimensions
    Contract-->>Metrics: YAML catalog (5 metrics, 4 dimensions)
    Metrics->>Audit: Log list_approved_metrics (SUCCESS, 0 ms)
    Metrics-->>LLM: Return approved catalog

    LLM->>MCP: query_governed_metric(metric_name, group_by, limit)
    MCP->>Metrics: Validate against CATALOG

    alt Unapproved metric or dimension
        Metrics->>Audit: Log ERROR (0 ms)
        Audit->>Sink: WRITE_APPEND (or JSONL fallback)
        Metrics-->>UI: Raise ValueError before BigQuery call
    else Approved metric and dimension
        Metrics->>BQ: Execute parameterized SQL on mart_revenue_summary
        BQ-->>Metrics: Aggregated result rows
        Metrics->>Audit: Non-blocking load_table_from_json()
        Audit->>Sink: WRITE_APPEND (or .audit_fallback.jsonl on outage)
        Metrics-->>LLM: Return structured dict
        LLM-->>UI: Synthesized answer
UI-->>User: Render governed response
    end
```

---
---

## 2. Physical Data Serving & Staging Objects (`semantic-demo-519320`, `US`)

| Layer | BigQuery Dataset | Exact Objects | Purpose |
| :--- | :--- | :--- | :--- |
| **Bronze** | `semantic_bronze` | `stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events` | Staging views standardizing naming and types with no business logic. |
| **Silver** | `semantic_silver` | `dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events` | Conformed layer integrating structured e-commerce data with `raw_return_tickets`. |
| **Gold** | `semantic_gold` | `mart_revenue_summary` *(active serving target)*, `mart_customer_funnel`, `agent_audit_log` | Pre-aggregated marts and persistent `type: "operations"` audit table. |

---

## 3. Control Plane Function Contracts (`metric_tools.py`)

| Function Signature | Purpose | Guardrail Behavior |
| :--- | :--- | :--- |
| `_load_metrics_catalog() -> dict` | Loads `consumption_metrics.yaml` (`v2.0.0`) into memory (`CATALOG`). | Fails fast on missing or invalid YAML. |
| `_get_bq_client()` | Returns the BigQuery client for query execution. | Not invoked when validation rejects a request. |
| `list_approved_metrics() -> dict` | Exposes the 5 approved metrics and 4 allowed dimensions. | Called first by Gemini system instructions (`temperature=0`). |
| `query_governed_metric(metric_name: str, group_by: str, limit: int = 10) -> dict` | Queries `semantic_gold.mart_revenue_summary`. | Raises `ValueError` on unapproved metric or dimension before BigQuery is called. |

---

## 4. Audit Sink Schema (`semantic_gold.agent_audit_log`)

* **Table definition:** Dataform `type: "operations"` using `CREATE TABLE IF NOT EXISTS` so pipeline re-runs preserve historical logs.
* **Write mode:** `load_table_from_json()` with `WRITE_APPEND` (free-tier compatible; no paid streaming inserts).

| Field | Type / Format | Example |
| :--- | :--- | :--- |
| `event_timestamp` | UTC Timestamp | `2026-12-31 19:29:47` |
| `tool_name` | String | `query_governed_metric`, `list_approved_metrics` |
| `status` | String | `SUCCESS`, `ERROR` |
| `latency_ms` | Integer (ms) | `1287` (live query), `0` (catalog read or blocked call) |

---

## 5. Error Handling & Fallback Matrix

| Condition | Detection Point | Runtime Action | Audit Outcome |
| :--- | :--- | :--- | :--- |
| Unapproved metric name | `metric_tools.py` (`CATALOG` check) | Raises `ValueError`; `_get_bq_client()` not called | Logged as `ERROR` (`0 ms`) |
| Unapproved `group_by` dimension | `metric_tools.py` (`allowed_dimensions` check) | Raises `ValueError`; `_get_bq_client()` not called | Logged as `ERROR` (`0 ms`) |
| Missing `GEMINI_API_KEY` | `test_agent.py` (`run_demo`) | Raises `RuntimeError`; caught safely by `app.py` | No BigQuery call executed |
| BigQuery audit sink unavailable | `audit_logger.py` | Appends JSONL event to `.audit_fallback.jsonl` | Buffered locally for replay |
| Invalid YAML syntax in PR | `.github/workflows/ci.yml` | PyYAML validation + `pytest` fail CI before merge | Blocked in CI |

---

## 6. Automated Contract Tests (`tests/test_contracts.py`)

1. `ontology.yaml` parses as a non-empty YAML mapping.
2. `consumption_metrics.yaml` contains the 5 approved metrics (`total_gross_revenue`, `total_gross_margin`, `gross_margin_pct`, `total_orders`, `return_rate_pct`).
3. No duplicate metric names exist.
4. Allowed dimensions match `category`, `brand`, `country`, `order_date`.
5. Unapproved terms (`drop_table`, `arbitrary_sql`, `unknown_revenue`) are absent from the allow-list.
6. Mocked `_get_bq_client` confirms `query_governed_metric("unapproved_metric", "category")` raises `ValueError` with zero BigQuery calls.
7. Mocked `_get_bq_client` confirms `query_governed_metric("total_gross_revenue", "unapproved_dim")` raises `ValueError` with zero BigQuery calls.
