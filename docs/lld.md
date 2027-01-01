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
