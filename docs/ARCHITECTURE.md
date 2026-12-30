# Enterprise Architecture — 5-Layer Semantic Layer & MCP Control Plane

This document presents the enterprise logical architecture, governance guardrail flow, and production scale-out blueprint for the **BigQuery + FastMCP + Gemini** semantic layer reference implementation (`semantic-demo-519320`).

---

## 1. Enterprise Technical Architecture (Current PoC)

```mermaid
flowchart TB
    classDef client fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#174EA6,font-weight:bold;
    classDef ai fill:#F3E8FD,stroke:#8430CE,stroke-width:1.5px,color:#5A1B8E,font-weight:bold;
    classDef control fill:#E6F4EA,stroke:#137333,stroke-width:1.5px,color:#0D652D,font-weight:bold;
    classDef gov fill:#FEF7E0,stroke:#B06000,stroke-width:1.5px,color:#7A4100;
    classDef data fill:#E4F7FB,stroke:#007B83,stroke-width:1.5px,color:#004D54,font-weight:bold;
    classDef source fill:#F1F3F4,stroke:#5F6368,stroke-width:1.5px,color:#3C4043,stroke-dasharray: 5 5;

    subgraph P1["1. Consumption & Experience Layer"]
        direction LR
        UI["Gradio Web UI<br/>(app.py :8080)"]:::client
        CLI["CLI Runner<br/>(test_agent.py)"]:::client
    end

    subgraph P2["2. AI Reasoning & Orchestration Layer"]
        direction LR
        LLM["Gemini 3.5 Flash-Lite<br/>(google-genai SDK)"]:::ai
        SYS["System Guardrail Policy<br/>(No raw SQL · Tool-first)"]:::gov
    end

    subgraph P3["3. Semantic Control Plane (Trust Boundary)"]
        direction LR
        MCP["FastMCP Tool Server<br/>(mcp_server.py)"]:::control
        VAL["Allowlist Validator<br/>(Metric + Dimension Gate)"]:::control
        YAML["Metric Contract<br/>(consumption_metrics.yaml)<br/>• total_net_revenue<br/>• avg_fulfillment_hours<br/>• product_profit_margin_pct"]:::gov
        ENV["Local Secrets (.env)<br/>Excluded via .gitignore"]:::gov
    end

    subgraph P4["4. Analytical Data Platform (Google Cloud)"]
        direction LR
        BQ["BigQuery Analytical Mart<br/>semantic-demo-519320<br/>semantic_demo.v_sales_enriched"]:::data
    end

    subgraph P5["5. Enterprise Source Layer"]
        direction LR
        SRC["Operational / Public Sources<br/>(thelook_ecommerce or<br/>governed sample load)"]:::source
    end

    UI -->|"Natural Language"| CLI
    CLI <-->|"1. Prompt & Synthesis"| LLM
    SYS -.->|"Enforces"| LLM
    ENV -.->|"Auth Key"| CLI
    LLM ==>|"2. MCP Tool Calls Only<br/>list_approved_metrics()<br/>query_governed_metric()"| MCP
    MCP -->|"3. Load Definitions"| YAML
    MCP -->|"4. Validate Scope & Limit"| VAL
    VAL ==>|"5. Parameterized Aggregate SQL<br/>(Pushdown Execution)"| BQ
    SRC -.->|"Curated / Joined"| BQ
    BQ ==>|"6. Aggregated KPI Rows"| MCP
    MCP ==>|"7. Structured JSON + Definition"| LLM
```

---

## 2. Governance & Functional Decision Flow

```mermaid
flowchart LR
    classDef start fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#174EA6,font-weight:bold;
    classDef check fill:#FEF7E0,stroke:#B06000,stroke-width:1.5px,color:#7A4100,font-weight:bold;
    classDef block fill:#FCE8E6,stroke:#C5221F,stroke-width:1.5px,color:#A50E0E,font-weight:bold;
    classDef ok fill:#E6F4EA,stroke:#137333,stroke-width:1.5px,color:#0D652D,font-weight:bold;

    Q["Business Question<br/>'Compare net revenue and<br/>profit margin by category'"]:::start
    D["Discover Catalog<br/>list_approved_metrics()"]:::start
    G{"Metric & Dimension<br/>in YAML Allowlist?"}:::check
    REJ["Reject Request<br/>ValueError: Unapproved<br/>metric or dimension"]:::block
    RULE["Apply Locked KPI Logic<br/>(e.g., exclude Cancelled &<br/>Returned from Net Revenue)"]:::ok
    EXEC["Pushdown Aggregation<br/>BigQuery v_sales_enriched"]:::ok
    ANS["Grounded Executive Answer<br/>Footwear: $200.00 | 38.57%<br/>Apparel: $120.00 | 38.10%"]:::start

    Q --> D --> G
    G -- "No" --> REJ
    G -- "Yes" --> RULE --> EXEC --> ANS
```

---

## 3. Production Enterprise Target Architecture (Scale-Out Blueprint)

```mermaid
flowchart TB
    classDef edge fill:#E8F0FE,stroke:#1A73E8,stroke-width:1.5px,color:#174EA6,font-weight:bold;
    classDef sec fill:#FEF7E0,stroke:#B06000,stroke-width:1.5px,color:#7A4100,font-weight:bold;
    classDef prod fill:#E6F4EA,stroke:#137333,stroke-width:1.5px,color:#0D652D,font-weight:bold;
    classDef obs fill:#F3E8FD,stroke:#8430CE,stroke-width:1.5px,color:#5A1B8E,font-weight:bold;
    classDef lake fill:#E4F7FB,stroke:#007B83,stroke-width:1.5px,color:#004D54,font-weight:bold;

    subgraph EDGE["Edge & Identity"]
        U["BI / Chat / Copilot Clients"]:::edge
        IDP["OAuth2 / OIDC / Entra ID<br/>(SSO & RBAC Claims)"]:::sec
    end

    subgraph RUNTIME["Managed Runtime (Cloud Run / GKE)"]
        GW["API Gateway & Rate Limiter"]:::sec
        MCP_P["Remote HTTP MCP Server<br/>(Streamable HTTP, Autoscaled)"]:::prod
        SM["Secret Manager<br/>(Zero .env on Disk)"]:::sec
    end

    subgraph SEM["Enterprise Semantic Engine"]
        ENG["dbt MetricFlow / Cube /<br/>AtScale / Snowflake Semantic Views"]:::prod
        CICD["Git PR + CI/CD Metric Tests<br/>(Approval Gates)"]:::sec
    end

    subgraph LAKE["Governed Data Platform"]
        WH["BigQuery / Snowflake / Iceberg<br/>Row-Level Security (RLS) &<br/>Column Masking"]:::lake
    end

    subgraph OBS["Observability & Audit"]
        OTEL["OpenTelemetry Tracing<br/>& Token Telemetry"]:::obs
        LOG["Immutable Audit Log<br/>(User, Metric, SQL, Latency)"]:::obs
    end

    U --> IDP --> GW --> MCP_P
    SM -.->|"Runtime Credentials"| MCP_P
    CICD -.->|"Versioned Deploy"| ENG
    MCP_P --> ENG --> WH
    MCP_P -.->|"Telemetry"| OTEL
    MCP_P -.->|"Compliance Record"| LOG
```

---

## 4. PoC-to-Enterprise Component Mapping

| Layer | Current Portfolio Demo | Production Enterprise Target |
| :--- | :--- | :--- |
| **Semantic Engine** | `consumption_metrics.yaml` + Python parser | dbt MetricFlow, Cube, AtScale, or Snowflake Semantic Views |
| **Hosting & Transport** | Local `mcp_server.py` / `app.py` in Cloud Shell | Containerized remote HTTP MCP server on Cloud Run / GKE |
| **Identity & Secrets** | Local `.env` + default Cloud Shell credentials | OAuth2 / OIDC, Secret Manager, and warehouse RLS |
| **Governance & Audit** | Allowlist validator + console output | Git PR gates, OpenTelemetry tracing, and immutable audit logs |