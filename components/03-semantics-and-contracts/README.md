# Component 03: Semantics & Contracts (`ontology.yaml` & `consumption_metrics.yaml`)

[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)

---

## What / Why / How

* **What:** The Git-versioned semantic contract layer consisting of two YAML specifications at the repository root:
  * [`ontology.yaml`](../../ontology.yaml) (`v1.0.0`) — defines enterprise source domains, table grain, ownership, columns, and lineage across ERP, CRM/Catalog, Web Clickstream Telemetry, and Return Tickets.
  * [`consumption_metrics.yaml`](../../consumption_metrics.yaml) (`v2.0.0`) — the strict allow-list governing **5 approved metrics** and **4 allowed dimensions**, bound exclusively to `semantic-demo-519320.semantic_gold.mart_revenue_summary`.
* **Why:** Embedding KPI formulas and table definitions inside LLM system prompts leads to metric drift, hallucinated column names, and unauthorized access to raw tables. Treating contracts as version-controlled YAML makes business logic auditable via Git pull requests and enforceable in Python before any BigQuery call is made.
* **How:** FastMCP tools load these YAML files directly at runtime (`ontology_tools.py` reads `ontology.yaml`; `metric_tools.py` loads `consumption_metrics.yaml` into `CATALOG`), while GitHub Actions (`.github/workflows/ci.yml`) validates YAML syntax with PyYAML and executes `tests/test_contracts.py` on every push and PR.

### Inputs & Outputs

| Direction | Artifact | Role |
| :--- | :--- | :--- |
| **Inputs (Human / Governance)** | Git Pull Requests to `main` | Peer-reviewed updates to entities, lineage, metric SQL expressions, and allow-listed dimensions. |
| **Inputs (Warehouse Anchor)** | `semantic-demo-519320.semantic_gold.mart_revenue_summary` | Physical Gold serving table referenced by `source_view` in `consumption_metrics.yaml`. |
| **Outputs (Runtime)** | `ontology_tools.py` & `metric_tools.py` | Serves ontology metadata to the agent and enforces `CATALOG` allow-list checks before querying BigQuery. |
| **Outputs (Verification)** | `tests/test_contracts.py` & `.github/workflows/ci.yml` | Blocks invalid YAML, missing/duplicate metrics, unapproved terms, and bypass regressions in CI. |

---

## High-Level Design (HLD)

### Contract Governance Flow

```mermaid
flowchart LR
    subgraph GIT["Git-Versioned Contracts (Repo Root)"]
        ONT["ontology.yaml (v1.0.0)<br/>4 Source Domains · 7 Tables"]
        MET["consumption_metrics.yaml (v2.0.0)<br/>5 Approved Metrics · 4 Dimensions"]
    end

    subgraph CI["CI Validation (.github/workflows/ci.yml)"]
        YAML_CHK["PyYAML Syntax Check"]
        PYTEST["pytest -v<br/>tests/test_contracts.py"]
    end

    subgraph MCP["FastMCP Control Plane"]
        O_TOOL["ontology_tools.py<br/>Discovery & Lineage"]
        M_TOOL["metric_tools.py<br/>Allow-List Gate (CATALOG)"]
    end

    subgraph BQ["BigQuery Serving Target"]
        MART["semantic_gold.mart_revenue_summary"]
    end

    ONT --> O_TOOL
    MET --> M_TOOL
    ONT & MET --> YAML_CHK --> PYTEST
    M_TOOL -->|"Validated SQL only"| MART
```

### Separation of Concerns

| Contract File | Version | Audience / Consumer | What It Governs |
| :--- | :--- | :--- | :--- |
| [`ontology.yaml`](../../ontology.yaml) | `1.0.0` | `ontology_tools.py`, analysts, data engineers | Business domains, owners, source table refs, grain, and column descriptions. |
| [`consumption_metrics.yaml`](../../consumption_metrics.yaml) | `2.0.0` | `metric_tools.py`, FastMCP, Gemini AFC | Exact `source_view`, approved metric names, deterministic `sql_expr` formulas, and `allowed_dimensions`. |

---

## Low-Level Design (LLD)

### 1. Ontology Inventory (`ontology.yaml` v1.0.0)

| Domain Key | Owner | Declared Tables | Primary Grain |
| :--- | :--- | :--- | :--- |
| `erp_order_core` | ERP Engineering Team | `orders`, `order_items` | `order_id`, `id` |
| `crm_customer_catalog` | Customer & Catalog Analytics Team | `users`, `products`, `inventory_items` | `id` |
| `web_clickstream_telemetry` | Digital Growth & Analytics Team | `events` | `id` |
| `unstructured_return_tickets` | Customer Support & QA Team | `raw_return_tickets` (`semantic_bronze.raw_return_tickets`) | `ticket_id` |

### 2. Governed Metrics Catalog (`consumption_metrics.yaml` v2.0.0)

* **Target `layer`:** `consumption`
* **Bound `source_view`:** `semantic-demo-519320.semantic_gold.mart_revenue_summary`
* **Allowed dimensions (all 5 metrics):** `category`, `brand`, `country`, `order_date`

| Metric Name | SQL Expression (`sql_expr`) | Description |
| :--- | :--- | :--- |
| `total_gross_revenue` | `ROUND(SUM(gross_revenue), 2)` | Total gross revenue (sum of `sale_price`) from the Gold revenue summary mart. |
| `total_gross_margin` | `ROUND(SUM(gross_margin), 2)` | Total gross margin dollars from the Gold revenue summary mart. |
| `gross_margin_pct` | `ROUND((SUM(gross_margin) / NULLIF(SUM(gross_revenue), 0)) * 100, 2)` | Gross profit margin percentage: `(SUM(gross_margin) / SUM(gross_revenue)) * 100`. |
| `total_orders` | `SUM(total_orders)` | Total distinct orders. |
| `return_rate_pct` | `ROUND((SUM(returned_orders) / NULLIF(SUM(total_orders), 0)) * 100, 2)` | Percentage of orders returned or linked to a return ticket: `(SUM(returned_orders) / SUM(total_orders)) * 100`. |

### 3. Automated Contract Tests & Error Matrix

| Check / Failure Condition | Enforcement Point | Behavior |
| :--- | :--- | :--- |
| Empty or malformed YAML | `tests/test_contracts.py` (`test_ontology_yaml_valid`) + CI PyYAML step | Fails CI immediately before merge. |
| Missing approved metric | `test_consumption_metrics_has_expected_metrics` | Asserts all 5 expected metrics are present. |
| Duplicate metric names | `test_consumption_metrics_has_no_duplicate_names` | Fails if duplicate names are introduced in a list-form catalog. |
| Missing allowed dimension | `test_allowed_dimensions_match_contract` | Verifies `category`, `brand`, `country`, `order_date` when top-level dimensions are declared. |
| Dangerous/unapproved terms | `test_unapproved_metric_not_in_allowlist` | Asserts `drop_table`, `arbitrary_sql`, and `unknown_revenue` are absent. |
| Unapproved metric at runtime | `test_query_governed_metric_rejects_unapproved_metric_before_bq` | Mocks `_get_bq_client`; confirms `ValueError("Unapproved metric")` with **0 BigQuery calls**. |
| Unapproved dimension at runtime | `test_query_governed_metric_rejects_unapproved_dimension_before_bq` | Mocks `_get_bq_client`; confirms `ValueError("not allowed")` with **0 BigQuery calls**. |

---

## Step-by-Step Build & Verification

### 1. Validate YAML Syntax Locally (Matches CI)
```bash
python3 -c "
import yaml
from pathlib import Path
for p in [Path('ontology.yaml'), Path('consumption_metrics.yaml')]:
    data = yaml.safe_load(p.read_text(encoding='utf-8'))
    assert isinstance(data, dict) and data
    print('OK:', p, '-> version', data.get('version'))
"
```

### 2. Inspect the Approved Metrics & Dimensions
```bash
python3 -c "
import yaml
from pathlib import Path
cfg = yaml.safe_load(Path('consumption_metrics.yaml').read_text(encoding='utf-8'))
print('source_view:', cfg['source_view'])
for name, spec in cfg['metrics'].items():
    print(f' - {name}: dims={spec[\"allowed_dimensions\"]}')
"
```

### 3. Run the Automated Contract Test Suite
```bash
python3 -m pytest -v tests/test_contracts.py
```

### 4. Verify Change Workflow (Adding or Updating a Metric)
1. Ensure the required column exists in [`dataform/definitions/gold/mart_revenue_summary.sqlx`](../../dataform/definitions/gold/mart_revenue_summary.sqlx) (Component 02).
2. Add or update the metric entry in [`consumption_metrics.yaml`](../../consumption_metrics.yaml) and bump `version`.
3. Update `EXPECTED_METRICS` / `EXPECTED_DIMENSIONS` in [`tests/test_contracts.py`](../../tests/test_contracts.py) if changing the contract shape.
4. Run `python3 -m pytest -v tests/test_contracts.py` and push a PR so [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) validates YAML parsing, `pytest`, and Dataform SQLX compilation on Node.js 24.

---

**← Previous Stage:** [Component 02: Medallion Pipeline (Dataform & BigQuery)](../02-medallion-pipeline-dataform/README.md) · **Next Stage →** [Component 04: FastMCP Control Plane](../04-fastmcp-control-plane/README.md)
