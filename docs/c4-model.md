# C4 Model: `semantic-layer-05`

[← Back to Main Repository](../README.md) · [Architecture Overview](architecture.md) · [Low-Level Design](lld.md)

This document zooms into `semantic-layer-05` across Simon Brown's four C4 abstraction levels: **System Context (Level 1)**, **Containers (Level 2)**, **Components (Level 3)**, and **Code (Level 4)**.

---

## Visual Overview (Level 3: FastMCP Control Plane)

![C4 Level 3 FastMCP Control Plane Component Diagram](images/c4-level3-fastmcp.png)

---

## Level 1: System Context

Shows who uses `semantic-layer-05` and the external systems it interacts with.

| Actor / External System | Relationship to `semantic-layer-05` |
| :--- | :--- |
| **Business User / Analyst** | Submits natural-language KPI questions through the Gradio 6.0 chat UI (`app.py`) or CLI (`test_agent.py`). |
| **Analytics / Data Engineer** | Maintains Dataform SQLX models, `ontology.yaml`, and `consumption_metrics.yaml` (`v2.0.0`) via Git pull requests. |
| **Google Gemini API (`gemini-3.5-flash-lite`)** | Translates user questions into typed FastMCP tool calls via Automatic Function Calling (`chat.send_message()`). Never writes raw SQL. |
| **BigQuery Public Dataset (`bigquery-public-data.thelook_ecommerce`)** | Provides structured source tables (`orders`, `order_items`, `users`, `products`, `events`) read in place. |
| **Support Tickets (`raw_return_tickets`)** | Supplies return ticket records feeding directly into the Silver conformed layer. |
| **GitHub Actions (`.github/workflows/ci.yml`)** | Validates YAML contracts with PyYAML, runs the `pytest` suite, and compiles Dataform SQLX on Node.js 24. |

---

## Level 2: Containers

Shows the separately runnable or deployable units that make up the system.

| Container | Technology | Responsibility |
| :--- | :--- | :--- |
| **Web / CLI Frontend** | Gradio 6.0 (`app.py`) / Python (`test_agent.py`) | Renders the Control Plane sidebar, accepts user prompts, and displays governed responses or caught `ValueError` rejections. |
| **FastMCP Control Plane** | Python (`mcp_server.py` + tool modules) | Exposes typed MCP tools, injects ontology/context metadata, validates allow-lists, and logs audit events asynchronously. |
| **Medallion Data Pipeline** | Dataform SQLX (`dataform/definitions/`) | Transforms `semantic_bronze` → `semantic_silver` → `semantic_gold` and persists `agent_audit_log`. |
| **Analytical Data Store** | Google BigQuery (`semantic-demo-519320`, `US`) | Hosts staging views, conformed layer, `mart_revenue_summary` *(active serving target)*, `mart_customer_funnel`, and `agent_audit_log`. |
| **Governance Contract Store** | Git (`ontology.yaml`, `consumption_metrics.yaml`) | Version-controlled source of truth for business entities, lineage, approved metrics, and allowed dimensions. |
| **Local Outage Buffer** | JSON Lines (`.audit_fallback.jsonl`) | Captures audit events locally when BigQuery is unreachable or returns a write error. |

---

## Level 3: Components (FastMCP Control Plane)

Zooms inside the **FastMCP Control Plane** container to show internal module boundaries and external dependencies.

```mermaid
flowchart TB
    Client["Gradio UI (app.py) / CLI (test_agent.py)<br/>Gemini 3.5 Flash-Lite (AFC)"]

    subgraph CP["FastMCP Control Plane Container"]
        direction TB
        Entry["mcp_server.py<br/>MCP entrypoint & tool registration"]
        Cfg["config.py<br/>WAREHOUSE_TARGET & env config"]
        Ont["ontology_tools.py<br/>Domain, table & lineage discovery"]
        Ctx["context_tools.py<br/>Semantic context & audit sink metadata"]
        Met["metric_tools.py<br/>Allow-list gate & governed SQL execution"]
        Aud["audit_logger.py<br/>Non-blocking batch logger"]
    end

    YAML["Git Contracts<br/>ontology.yaml · consumption_metrics.yaml"]
    BQ["BigQuery Serving Layer<br/>semantic_gold.mart_revenue_summary"]
    AuditBQ["BigQuery Audit Sink<br/>semantic_gold.agent_audit_log"]
    Fallback[".audit_fallback.jsonl<br/>Local outage buffer"]

    Client -->|"Tool calls (AFC)"| Entry
    Entry --> Ont
    Entry --> Ctx
    Entry --> Met
    Entry --> Cfg
    Ont --> YAML
    Met --> YAML
    Met -->|"Approved SQL only"| BQ
    Met --> Aud
    Aud -->|"WRITE_APPEND"| AuditBQ
    Aud -.->|"On BQ error"| Fallback
```

| Module | Internal Responsibility | Key Collaborators |
| :--- | :--- | :--- |
| `mcp_server.py` | FastMCP entrypoint registering all governed tools (`list_approved_metrics`, `query_governed_metric`, ontology/context tools). | `app.py`, `test_agent.py`, internal tool modules |
| `config.py` | Centralizes `WAREHOUSE_TARGET` (`bigquery`, `snowflake`, `aws`), project ID (`semantic-demo-519320`), and dataset settings. | `mcp_server.py`, warehouse connector layer |
| `ontology_tools.py` | Reads `ontology.yaml` to answer domain, entity, table, and medallion lineage discovery calls. | `ontology.yaml`, `mcp_server.py` |
| `context_tools.py` | Exposes semantic context and audit sink metadata (`semantic_gold.agent_audit_log`) to the agent layer. | `mcp_server.py` |
| `metric_tools.py` | Loads `consumption_metrics.yaml` (`v2.0.0`) into `CATALOG`, raises `ValueError` on unapproved metrics or dimensions before BigQuery is called, and runs parameterized SQL. | `consumption_metrics.yaml`, `mart_revenue_summary`, `audit_logger.py` |
| `audit_logger.py` | Writes non-blocking batch loads via `load_table_from_json()` (`WRITE_APPEND`) with local `.audit_fallback.jsonl` buffering on outage. | `agent_audit_log`, `.audit_fallback.jsonl` |

---

## Level 4: Code

Implementation-level details live directly inside the repository source files so documentation avoids drifting out of sync with runnable code:

* **Dataform SQLX:** [`../dataform/definitions/`](../dataform/definitions/)
* **YAML Contracts:** [`../ontology.yaml`](../ontology.yaml) and [`../consumption_metrics.yaml`](../consumption_metrics.yaml)
* **Control Plane & UI:** `mcp_server.py`, `config.py`, `ontology_tools.py`, `context_tools.py`, `metric_tools.py`, `audit_logger.py`, `app.py`, `test_agent.py`
* **Automated Verification:** [`../tests/test_contracts.py`](../tests/test_contracts.py) and [`../.github/workflows/ci.yml`](../.github/workflows/ci.yml)
