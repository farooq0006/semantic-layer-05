cd ~/semantic-layer-05
mkdir -p docs
cat <<'EOF' > docs/ARCHITECTURE.md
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