# Architecture: Governed Semantic Layer (`semantic-layer-05`)

```mermaid
flowchart LR
    classDef source fill:#F8F9FA,stroke:#5F6368,stroke-width:1.5px,color:#202124
    classDef bronze fill:#FEF7E0,stroke:#F9AB00,stroke-width:1.5px,color:#202124
    classDef silver fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#202124
    classDef gold fill:#E6F4EA,stroke:#137333,stroke-width:2px,color:#202124
    classDef control fill:#F3E8FD,stroke:#8430CE,stroke-width:1.5px,color:#202124
    classDef agent fill:#E8F0FE,stroke:#1967D2,stroke-width:2px,color:#202124
    classDef obs fill:#FCE8E6,stroke:#D93025,stroke-width:1.5px,color:#202124
    classDef cicd fill:#FFFFFF,stroke:#1A73E8,stroke-dasharray: 5 5,stroke-width:1.5px,color:#202124

    subgraph Z1["1. Data Sources"]
        direction TB
        S_ERP["🗄️ ERP / Order Core\norders · order_items"]:::source
        S_CRM["👤 CRM / Catalog\nusers · products"]:::source
        S_WEB["🌐 Web Telemetry\nevents"]:::source
        S_SUP["🎫 Support Tickets\nsemantic_bronze.raw_return_tickets"]:::source
    end

    subgraph Z2["2. BigQuery (semantic-demo-519320, US) · Dataform"]
        direction LR
        subgraph BR["Bronze · Staging Views"]
            direction TB
            B1["stg_orders\nstg_order_items\nstg_products\nstg_users\nstg_events"]:::bronze
        end
        subgraph SI["Silver · Conformed Layer"]
            direction TB
            SI1["dim_users\ndim_products\nfct_orders\nfct_order_items\nfct_web_events"]:::silver
        end
        subgraph GO["Gold · Serving Marts"]
            direction TB
            G_REV["📊 mart_revenue_summary\n(Active Target)"]:::gold
            G_FUN["📈 mart_customer_funnel"]:::gold
        end
        B1 --> SI1
        SI1 --> G_REV
        SI1 --> G_FUN
    end

    subgraph Z3["3. FastMCP Control Plane"]
        direction TB
        CFG["⚙️ config.py\nSOURCE_TABLE = mart_revenue_summary"]:::control
        SRV["🚀 mcp_server.py"]:::control
        T_ONT["🧭 ontology_tools.py"]:::control
        T_CTX["📚 context_tools.py"]:::control
        T_MET["🧮 metric_tools.py\nAllow-listed SQL Only"]:::control
        CFG --> T_MET
        SRV --> T_ONT & T_CTX & T_MET
    end

    subgraph Z4["4. AI Consumption"]
        direction TB
        AG["✨ test_agent.py\ngemini-3.5-flash-lite\nchat.send_message()"]:::agent
    end

    subgraph Z5["5. Observability & Fallback"]
        direction TB
        LOG["📝 audit_logger.py\nNon-blocking batch load"]:::obs
        G_AUD["🛡️ semantic_gold.agent_audit_log\n(type: operations · IF NOT EXISTS)"]:::obs
        FB["💾 .audit_fallback.jsonl\nLocal Offline Fallback"]:::obs
        LOG -->|"WRITE_APPEND"| G_AUD
        LOG -.->|"Fallback"| FB
    end

    subgraph Z6["6. Governance Contracts & CI/CD (GitHub)"]
        direction LR
        ONT["📘 ontology.yaml"]:::cicd
        MET["📏 consumption_metrics.yaml\n(v2.0.0 · 5 Metrics)"]:::cicd
        CI["⚙️ ci.yml\nPyYAML + Node 24 Dataform Compile"]:::cicd
        ONT --> CI
        MET --> CI
    end

    S_ERP & S_CRM & S_WEB --> B1
    S_SUP --> SI1
    G_REV <-->|"Governed SQL"| T_MET
    T_MET <-->|"AFC Tool Calls"| AG
    T_MET --> LOG
    ONT -.-> T_ONT
    MET -.-> T_MET

    style Z1 fill:#FFFFFF,stroke:#DADCE0,stroke-width:1.5px,color:#202124
    style Z2 fill:#FFFFFF,stroke:#1A73E8,stroke-width:2px,color:#174EA6
    style BR fill:#FFFCF0,stroke:#F9AB00,stroke-width:1px,color:#B06000
    style SI fill:#F4F8FE,stroke:#1A73E8,stroke-width:1px,color:#174EA6
    style GO fill:#F2FAF4,stroke:#137333,stroke-width:1px,color:#0D652D
    style Z3 fill:#FBF7FF,stroke:#8430CE,stroke-width:1.5px,color:#681DA8
    style Z4 fill:#F4F8FE,stroke:#1967D2,stroke-width:1.5px,color:#174EA6
    style Z5 fill:#FEF6F5,stroke:#D93025,stroke-width:1.5px,color:#A50E0E
    style Z6 fill:#F8F9FA,stroke:#5F6368,stroke-dasharray: 5 5,stroke-width:1.5px,color:#202124
```
