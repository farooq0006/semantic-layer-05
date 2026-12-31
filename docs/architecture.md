# Updated Architecture (`semantic-layer-05`)

```mermaid
flowchart TB
    subgraph GOV["🏛️ Governance Contracts & CI/CD (GitHub)"]
        ONT["📘 ontology.yaml
Entities, Domains & Lineage"]
        MET["📏 consumption_metrics.yaml (v2.0.0)
5 Approved Metrics -> mart_revenue_summary"]
        CI["⚙️ .github/workflows/ci.yml
PyYAML Check + Node 24 Dataform Compile"]
        ONT --> CI
        MET --> CI
    end

    subgraph SRC["🔌 Data Sources (bigquery-public-data.thelook_ecommerce + Raw)"]
        S_ERP["🗄️ Structured: ERP / Order Core
orders, order_items"]
        S_CRM["👤 Structured: CRM / Catalog
users, products"]
        S_WEB["🌐 Semi-Structured: Telemetry
events"]
        S_SUP["🎫 Unstructured: Support
semantic_bronze.raw_return_tickets"]
    end

    subgraph BQ["☁️ BigQuery (semantic-demo-519320, US) & Dataform"]
        direction TB
        subgraph BRONZE["🥉 semantic_bronze"]
            BR["👁️ Staging Views
stg_orders, stg_order_items,
stg_products, stg_users, stg_events"]
        end

        subgraph SILVER["🥈 semantic_silver"]
            SI["🧱 Conformed Dims & Facts
dim_users, dim_products,
fct_orders, fct_order_items, fct_web_events"]
        end

        subgraph GOLD["🥇 semantic_gold"]
            G_REV["📊 mart_revenue_summary
(Active Consumption Target)"]
            G_FUN["📈 mart_customer_funnel"]
            G_AUD["🛡️ agent_audit_log
(type: operations, CREATE TABLE IF NOT EXISTS)"]
        end

        S_ERP & S_CRM & S_WEB --> BR
        S_SUP --> SI
        BR --> SI
        SI --> G_REV & G_FUN
    end

    subgraph MCP["🎛️ FastMCP Control Plane (Modular Python)"]
        CFG["⚙️ config.py
SOURCE_TABLE = semantic_gold.mart_revenue_summary"]
        SRV["🚀 mcp_server.py"]
        T_ONT["🧭 ontology_tools.py
Domain & Lineage Discovery"]
        T_CTX["📚 context_tools.py
Semantic Context & Audit Info"]
        T_MET["🧮 metric_tools.py
Allow-listed SQL Execution"]
        LOG["📝 audit_logger.py
Reused Client, Non-Blocking
load_table_from_json()"]

        SRV --> T_ONT & T_CTX & T_MET
        CFG --> T_MET & LOG
        MET --> T_MET
        ONT --> T_ONT
        T_MET --> LOG
    end

    subgraph CONSUME["🤖 Consumption & Local Fallback"]
        AG["✨ test_agent.py
gemini-3.5-flash-lite
client.chats.create().send_message()"]
        FB["💾 .audit_fallback.jsonl
Offline / Error Fallback"]
    end

    AG <-->|"🔄 AFC Tool Calls"| SRV
    T_MET -->|"🔒 Governed SQL (No Raw LLM SQL)"| G_REV
    LOG -->|"📦 Free-Tier Batch Load (WRITE_APPEND)"| G_AUD
    LOG -.->|"⚠️ Fallback"| FB
```
