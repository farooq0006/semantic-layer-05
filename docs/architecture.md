# Updated Architecture (`semantic-layer-05`)

```mermaid
flowchart TB
    subgraph GOV["Governance Contracts & CI/CD (GitHub)"]
        ONT["ontology.yaml"]
        MET["consumption_metrics.yaml (v2.0.0)"]
        CI[".github/workflows/ci.yml (Node 24 + Dataform Compile)"]
        ONT --> CI
        MET --> CI
    end

    subgraph BQ["BigQuery (semantic-demo-519320, US) & Dataform"]
        BR["semantic_bronze (staging views + raw_return_tickets)"]
        SI["semantic_silver (dims + facts)"]
        G_REV["semantic_gold.mart_revenue_summary"]
        G_FUN["semantic_gold.mart_customer_funnel"]
        G_AUD["semantic_gold.agent_audit_log (operations)"]
        BR --> SI --> G_REV & G_FUN
    end

    subgraph MCP["FastMCP Control Plane"]
        CFG["config.py"]
        SRV["mcp_server.py"]
        T_MET["metric_tools.py"]
        LOG["audit_logger.py (non-blocking load_table_from_json)"]
        SRV --> T_MET --> LOG
        CFG --> T_MET & LOG
        MET --> T_MET
    end

    AG["test_agent.py (gemini-3.5-flash-lite chat AFC)"]
    AG <--> SRV
    T_MET --> G_REV
    LOG --> G_AUD
```
