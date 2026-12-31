# Architecture: Governed Semantic Layer (`semantic-layer-05`)

![Governed Semantic Layer Architecture](images/semantic-architect.png)

This document defines the end-to-end architecture for `semantic-layer-05`, structured around Google Cloud Well-Architected principles: **strict separation of concerns**, **contract-first governance**, **deterministic metric execution**, and **immutable observability**.

---

## Interactive Architecture Diagram

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '14px', 'fontFamily': 'Roboto, Arial, sans-serif'}, 'flowchart': {'nodeSpacing': 28, 'rankSpacing': 48, 'padding': 14}}}%%
flowchart LR
    classDef source fill:#F8F9FA,stroke:#5F6368,stroke-width:1.5px,color:#202124
    classDef bronze fill:#FEF7E0,stroke:#F9AB00,stroke-width:1.5px,color:#202124
    classDef silver fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#202124
    classDef gold fill:#E6F4EA,stroke:#137333,stroke-width:2px,color:#202124
    classDef control fill:#F3E8FD,stroke:#8430CE,stroke-width:1.5px,color:#202124
    classDef agent fill:#E8F0FE,stroke:#1967D2,stroke-width:2px,color:#202124
    classDef obs fill:#FCE8E6,stroke:#D93025,stroke-width:1.5px,color:#202124
    classDef cicd fill:#FFFFFF,stroke:#1A73E8,stroke-dasharray:5 5,stroke-width:1.5px,color:#202124

    subgraph Z1["1. Data Sources (thelook_ecommerce + Raw)"]
        direction TB
        S_ERP["ERP / Order Core<br/>orders · order_items"]:::source
        S_CRM["CRM / Catalog<br/>users · products"]:::source
        S_WEB["Web Telemetry<br/>events"]:::source
        S_SUP["Support Tickets<br/>raw_return_tickets"]:::source
    end

    subgraph Z2["2. BigQuery (semantic-demo-519320, US) · Dataform"]
        direction LR
        BR["Bronze · Staging Views<br/>stg_orders · stg_order_items<br/>stg_products · stg_users<br/>stg_events"]:::bronze
        SI["Silver · Conformed Layer<br/>dim_users · dim_products<br/>fct_orders · fct_order_items<br/>fct_web_events"]:::silver
        GO["Gold · Serving Marts<br/>mart_revenue_summary (Active)<br/>mart_customer_funnel"]:::gold
        BR --> SI --> GO
    end

    subgraph Z3["3. FastMCP Control Plane"]
        direction TB
        SRV["mcp_server.py · config.py"]:::control
        T_MET["metric_tools.py<br/>Allow-listed SQL Only"]:::control
        T_OTH["ontology_tools.py<br/>context_tools.py"]:::control
        SRV --> T_MET & T_OTH
    end

    subgraph Z4["4. AI Consumption"]
        direction TB
        AG["test_agent.py<br/>gemini-3.5-flash-lite<br/>chat.send_message()"]:::agent
    end

    subgraph Z5["5. Observability & Fallback"]
        direction TB
        LOG["audit_logger.py<br/>Non-blocking batch load"]:::obs
        G_AUD["agent_audit_log<br/>operations · IF NOT EXISTS"]:::obs
        FB[".audit_fallback.jsonl<br/>Offline Fallback"]:::obs
        LOG -->|"WRITE_APPEND"| G_AUD
        LOG -.->|"Fallback"| FB
    end

    subgraph Z6["6. Governance Contracts & CI/CD (GitHub)"]
        direction LR
        ONT["ontology.yaml<br/>Entities & Lineage"]:::cicd
        MET["consumption_metrics.yaml<br/>v2.0.0 · 5 Metrics"]:::cicd
        CI["ci.yml<br/>PyYAML + Node 24 Compile"]:::cicd
        ONT --> CI
        MET --> CI
    end

    S_ERP & S_CRM & S_WEB --> BR
    S_SUP --> SI
    GO <-->|"Governed SQL"| T_MET
    T_MET <-->|"AFC Tool Calls"| AG
    T_MET --> LOG
    Z6 -.->|"Governs"| Z3

    style Z1 fill:#FFFFFF,stroke:#DADCE0,stroke-width:1.5px,color:#202124
    style Z2 fill:#FFFFFF,stroke:#1A73E8,stroke-width:2px,color:#174EA6
    style Z3 fill:#FBF7FF,stroke:#8430CE,stroke-width:1.5px,color:#681DA8
    style Z4 fill:#F4F8FE,stroke:#1967D2,stroke-width:1.5px,color:#174EA6
    style Z5 fill:#FEF6F5,stroke:#D93025,stroke-width:1.5px,color:#A50E0E
    style Z6 fill:#F8F9FA,stroke:#5F6368,stroke-dasharray:5 5,stroke-width:1.5px,color:#202124
```

---

## Layer-by-Layer Architecture Breakdown

### 1. Data Sources (`thelook_ecommerce` + Raw)
Source systems are decoupled from consumption through BigQuery source declarations:
- **ERP / Order Core:** `orders`, `order_items`
- **CRM / Catalog:** `users`, `products`
- **Web Telemetry:** `events`
- **Support Tickets:** `raw_return_tickets` (feeds directly into the Silver conformed layer)

### 2. BigQuery (`semantic-demo-519320`, US) · Dataform Medallion
All warehouse transformations are version-controlled SQLX models compiled and executed with Dataform:
- **Bronze (`semantic_bronze`):** Raw staging views (`stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`) that standardize naming and data types without business logic.
- **Silver (`semantic_silver`):** Conformed dimensions (`dim_users`, `dim_products`) and fact tables (`fct_orders`, `fct_order_items`, `fct_web_events`) integrating structured e-commerce data with `raw_return_tickets`.
- **Gold (`semantic_gold`):** Pre-aggregated, analytics-ready marts — `mart_revenue_summary` (active serving target for governed metrics) and `mart_customer_funnel`.

### 3. FastMCP Control Plane
The FastMCP server isolates the LLM from raw warehouse schemas so agents never generate arbitrary text-to-SQL:
- **`mcp_server.py` & `config.py`:** Server entrypoint and environment-driven target configuration.
- **`metric_tools.py`:** Executes only allow-listed SQL bound to approved metrics and dimensions in `consumption_metrics.yaml`.
- **`ontology_tools.py` & `context_tools.py`:** Expose business entity metadata, lineage, and semantic context from `ontology.yaml`.

### 4. AI Consumption
- **`test_agent.py`:** Runs `gemini-3.5-flash-lite` using `chat.send_message()` with Automatic Function Calling (AFC).
- All user questions are translated into typed tool calls against FastMCP rather than free-form SQL queries.

### 5. Observability & Offline Fallback
Every tool invocation produces an auditable execution record without blocking the agent response:
- **`audit_logger.py`:** Executes non-blocking batch loads (`WRITE_APPEND`).
- **`agent_audit_log`:** Managed as a Dataform `type: "operations"` table with `CREATE TABLE IF NOT EXISTS` so pipeline re-runs preserve historical audit logs.
- **`.audit_fallback.jsonl`:** Captures audit records locally if BigQuery is unreachable or returns a write error.

### 6. Governance Contracts & CI/CD (GitHub)
Metric definitions and lineage are treated as code:
- **`ontology.yaml`:** Canonical definitions of entities and lineage relationships.
- **`consumption_metrics.yaml` (v2.0.0):** Defines the 5 approved metrics and their allowed dimensions.
- **`ci.yml`:** GitHub Actions workflow validating YAML contracts with **PyYAML** and compiling the Dataform SQLX project on **Node.js 24**.

---

## End-to-End Request Lifecycle

1. A user submits a business question to `test_agent.py` (`gemini-3.5-flash-lite`).
2. Gemini invokes FastMCP tools via AFC (`ontology_tools.py` / `context_tools.py` / `metric_tools.py`).
3. `metric_tools.py` validates the requested metric and dimension against `consumption_metrics.yaml` (v2.0.0).
4. Governed SQL executes solely against `semantic_gold.mart_revenue_summary`.
5. `audit_logger.py` appends tool metadata asynchronously to `agent_audit_log` (`WRITE_APPEND`), falling back to `.audit_fallback.jsonl` on failure.
6. The verified metric result is returned to the user with consistent business definitions.
