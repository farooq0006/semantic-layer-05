# Architecture: Governed Semantic Layer (`semantic-layer-05`)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '15px', 'fontFamily': 'Roboto, Arial, sans-serif'}, 'flowchart': {'nodeSpacing': 30, 'rankSpacing': 45, 'padding': 16}}}%%
flowchart TB
    classDef source fill:#F8F9FA,stroke:#5F6368,stroke-width:1.5px,color:#202124
    classDef bronze fill:#FEF7E0,stroke:#F9AB00,stroke-width:1.5px,color:#202124
    classDef silver fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#202124
    classDef gold fill:#E6F4EA,stroke:#137333,stroke-width:2px,color:#202124
    classDef control fill:#F3E8FD,stroke:#8430CE,stroke-width:1.5px,color:#202124
    classDef agent fill:#E8F0FE,stroke:#1967D2,stroke-width:2px,color:#202124
    classDef obs fill:#FCE8E6,stroke:#D93025,stroke-width:1.5px,color:#202124
    classDef cicd fill:#FFFFFF,stroke:#1A73E8,stroke-dasharray: 5 5,stroke-width:1.5px,color:#202124

    subgraph Z6["6. Governance Contracts & CI/CD (GitHub)"]
        direction LR
        ONT["📘 ontology.yaml<br/>Entities & Lineage"]:::cicd
        MET["📏 consumption_metrics.yaml<br/>v2.0.0 · 5 Metrics"]:::cicd
        CI["⚙️ ci.yml<br/>PyYAML + Node 24 Compile"]:::cicd
        ONT --> CI
        MET --> CI
    end

    subgraph Z1["1. Data Sources (thelook_ecommerce + Raw)"]
        direction LR
        S_ERP["🗄️ ERP / Order Core<br/>orders · order_items"]:::source
        S_CRM["👤 CRM / Catalog<br/>users · products"]:::source
        S_WEB["🌐 Web Telemetry<br/>events"]:::source
        S_SUP["🎫 Support Tickets<br/>raw_return_tickets"]:::source
    end

    subgraph Z2["2. BigQuery (semantic-demo-519320, US) · Dataform"]
        direction LR
        BR["🥉 Bronze · Staging<br/>stg_orders · stg_order_items<br/>stg_products · stg_users · stg_events"]:::bronze
        SI["🥈 Silver · Conformed<br/>dim_users · dim_products<br/>fct_orders · fct_order_items · fct_web_events"]:::silver
        GO["🥇 Gold · Serving Marts<br/>📊 mart_revenue_summary (Active)<br/>📈 mart_customer_funnel"]:::gold
        BR --> SI --> GO
    end

    subgraph Z3["3. FastMCP Control Plane"]
        direction TB
        SRV["🚀 mcp_server.py · config.py"]:::control
        T_MET["🧮 metric_tools.py<br/>Allow-listed SQL Only"]:::control
        T_OTH["🧭 ontology_tools.py · 📚 context_tools.py"]:::control
        SRV --> T_MET & T_OTH
    end

    subgraph Z4["4. AI Consumption"]
        direction TB
        AG["✨ test_agent.py<br/>gemini-3.5-flash-lite<br/>chat.send_message()"]:::agent
    end

    subgraph Z5["5. Observability & Fallback"]
        direction TB
        LOG["📝 audit_logger.py<br/>Non-blocking batch load"]:::obs
        G_AUD["🛡️ agent_audit_log<br/>operations · IF NOT EXISTS"]:::obs
        FB["💾 .audit_fallback.jsonl"]:::obs
        LOG -->|"WRITE_APPEND"| G_AUD
        LOG -.->|"Fallback"| FB
    end

    Z6 -.-> Z3
    S_ERP & S_CRM & S_WEB --> BR
    S_SUP --> SI
    GO <-->|"Governed SQL"| T_MET
    T_MET <-->|"AFC Tool Calls"| AG
    T_MET --> LOG

    style Z1 fill:#FFFFFF,stroke:#DADCE0,stroke-width:1.5px,color:#202124
    style Z2 fill:#FFFFFF,stroke:#1A73E8,stroke-width:2px,color:#174EA6
    style Z3 fill:#FBF7FF,stroke:#8430CE,stroke-width:1.5px,color:#681DA8
    style Z4 fill:#F4F8FE,stroke:#1967D2,stroke-width:1.5px,color:#174EA6
    style Z5 fill:#FEF6F5,stroke:#D93025,stroke-width:1.5px,color:#A50E0E
    style Z6 fill:#F8F9FA,stroke:#5F6368,stroke-dasharray: 5 5,stroke-width:1.5px,color:#202124
```
