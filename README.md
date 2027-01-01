<div align="center">

# Governed Semantic Layer (`semantic-layer-05`)

**Contract-first Medallion architecture exposed to Gemini agents via FastMCP — zero raw text-to-SQL.**

[![Validate Contracts & SQL](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml/badge.svg)](https://github.com/farooq0006/semantic-layer-05/actions/workflows/ci.yml)
![Warehouse](https://img.shields.io/badge/Warehouse-Google%20BigQuery-4285F4?logo=google-cloud&logoColor=white)
![Transformation](https://img.shields.io/badge/Transformation-Dataform-34A853?logo=google-cloud&logoColor=white)
![Agent Control](https://img.shields.io/badge/Agent%20Control-FastMCP-8430CE?logo=python&logoColor=white)
![LLM](https://img.shields.io/badge/LLM-Gemini%203.5%20Flash%20Lite-1A73E8?logo=google-gemini&logoColor=white)

</div>

---

## System Overview

`semantic-layer-05` pairs a **Google BigQuery + Dataform medallion pipeline** (project `semantic-demo-519320`, `US` multi-region) with **Git-versioned YAML contracts** and a **FastMCP Python control plane** so AI agents and downstream consumers query governed metrics rather than raw warehouse tables or unverified text-to-SQL.

By isolating raw sources from LLM prompts and enforcing allow-lists in Python before any BigQuery job runs, the platform eliminates metric drift, unauthorized joins, and unlogged tool execution.

<p align="center">
  <img src="docs/images/semantic-architect.png" alt="Governed Semantic Layer Architecture" width="100%" />
</p>

> **Deep-Dive Documentation:** [`docs/architecture.md`](docs/architecture.md) · [`docs/lld.md`](docs/lld.md) · [`docs/c4-model.md`](docs/c4-model.md) · [`docs/cross-cloud-architecture.md`](docs/cross-cloud-architecture.md) · [`docs/adr/`](docs/adr/) · [`docs/demo-output.md`](docs/demo-output.md)

---

## Architecture & Governance Flow

```mermaid
flowchart LR
    subgraph SRC["Sources"]
        E_PUB["bigquery-public-data.<br/>thelook_ecommerce"]
        TKT["semantic_bronze.<br/>raw_return_tickets"]
    end

    subgraph BQ["BigQuery · Dataform (US)"]
        BRZ["Bronze<br/>(semantic_bronze)"]
        SLV["Silver<br/>(semantic_silver)"]
        GLD["Gold<br/>mart_revenue_summary"]
        AUD["Gold Audit Sink<br/>agent_audit_log"]
    end

    subgraph GOV["YAML Contracts (Git)"]
        ONT["ontology.yaml<br/>(v1.0.0)"]
        MET["consumption_metrics.yaml<br/>(v2.0.0)"]
    end

    subgraph MCP["FastMCP Control Plane"]
        O_TOOL["ontology_tools.py<br/>(Discovery)"]
        M_TOOL["metric_tools.py<br/>(Allow-List SQL)"]
    end

    E_PUB --> BRZ --> SLV --> GLD
    TKT --> SLV
    ONT --> O_TOOL
    MET --> M_TOOL
    M_TOOL -->|"Governed queries only"| GLD
    O_TOOL & M_TOOL -->|"WRITE_APPEND / JSONL fallback"| AUD
```

* **Data Pipeline:** Public e-commerce tables (`thelook_ecommerce`) are declared in place (zero duplicate ETL) and transformed alongside `semantic_bronze.raw_return_tickets` through Bronze, Silver, and Gold (`semantic_gold.mart_revenue_summary`).
* **Contract Governance:** `ontology.yaml` (`v1.0.0`) models domains, ownership, grain, and source lineage for discovery via `ontology_tools.py`, while `consumption_metrics.yaml` (`v2.0.0`) binds approved metric SQL and dimensions to `metric_tools.py`.
* **Observability:** Tool invocations, latency, status, and errors are appended non-blockingly to `semantic_gold.agent_audit_log` (with local `.audit_fallback.jsonl` fallback when offline).

---

## Component Directory

Detailed schemas, SQLX inventories, diagrams, and runnable build/verification commands live inside each component README:

| Component | Focus | Guide |
| :--- | :--- | :--- |
| **01 · Sources & Ingestion** | Source boundary (`thelook_ecommerce` declarations + `raw_return_tickets`) and dataset provisioning | [components/01-sources-and-ingestion/README.md](components/01-sources-and-ingestion/README.md) |
| **02 · Medallion Pipeline (Dataform)** | Bronze, Silver, and Gold SQLX models, **medallion pipeline lineage table**, and GCP Dataform Compiled Graph guide | [components/02-medallion-pipeline-dataform/README.md](components/02-medallion-pipeline-dataform/README.md) |
| **03 · Semantics & Contracts** | `ontology.yaml` (`v1.0.0`) and `consumption_metrics.yaml` (`v2.0.0`) design guides, **contract & business-to-technical lineage**, and column alignment checks | [components/03-semantics-and-contracts/README.md](components/03-semantics-and-contracts/README.md) |
| **04 · FastMCP Control Plane** | `mcp_server.py`, `config.py`, `ontology_tools.py`, `context_tools.py`, `metric_tools.py`, and non-blocking `audit_logger.py` | [components/04-fastmcp-control-plane/README.md](components/04-fastmcp-control-plane/README.md) |
| **05 · Consumption UI & CI/CD** | Gradio 6.0 `app.py`, Gemini `test_agent.py` (AFC), `tests/test_contracts.py`, and `.github/workflows/ci.yml` (Node.js 24) | [components/05-consumption-ui-and-cicd/README.md](components/05-consumption-ui-and-cicd/README.md) |

---

## Governance & Verification

* **Approved Metrics (`consumption_metrics.yaml` v2.0.0):** 5 allow-listed metrics (`total_gross_revenue`, `total_gross_margin`, `gross_margin_pct`, `total_orders`, `return_rate_pct`) executed exclusively against `semantic_gold.mart_revenue_summary`.
* **Allowed Dimensions:** `category`, `brand`, `country`, `order_date` (all other metrics or dimensions raise `ValueError` before any BigQuery call is made).
* **Automated CI (`.github/workflows/ci.yml`):** Validates all `*.yaml` files with **PyYAML**, runs `pytest -v tests/test_contracts.py` on Python 3.12 (including mocked zero-BQ-call guardrail tests), and compiles Dataform SQLX on **Node.js 24** (`@dataform/cli@3.4.0`).
* **Local Quick Check:**
  ```bash
  pip install -r requirements.txt pytest
  python3 -m pytest -v tests/test_contracts.py
  npx --yes @dataform/cli@3.4.0 compile --project-dir=dataform
  ```
* **GCP Billing & Live Graph Note:** Project `semantic-demo-519320` currently runs without an active billing account. Repository documentation, static Mermaid diagrams, and GitHub Actions CI validation serve as the primary reference until billing and BigQuery Dataform Git linking (`main` branch) are enabled.

---

## Documentation Map

| Document | Contents |
| :--- | :--- |
| [`docs/architecture.md`](docs/architecture.md) | End-to-end architecture, interactive Mermaid diagram, and request lifecycle |
| [`docs/lld.md`](docs/lld.md) | Low-level sequence diagram, function contracts, audit schema, and error matrix |
| [`docs/c4-model.md`](docs/c4-model.md) | C4 Levels 1–4 (System Context through Code references) |
| [`docs/cross-cloud-architecture.md`](docs/cross-cloud-architecture.md) | Portability mapping for Snowflake and AWS (S3 / Glue / Iceberg / Athena) |
| [`docs/adr/`](docs/adr/) | Architecture Decision Records (ADR-001 through ADR-003) |
| [`docs/demo-output.md`](docs/demo-output.md) | Captured live agent Q&A transcript and matching BigQuery audit log evidence |
