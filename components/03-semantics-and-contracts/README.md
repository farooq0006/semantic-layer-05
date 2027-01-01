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

## End-to-End Walkthrough: Source -> YAML -> Tool Call

In plain English, **neither [`ontology.yaml`](../../ontology.yaml) nor [`consumption_metrics.yaml`](../../consumption_metrics.yaml) queries BigQuery directly.** Dataform builds and refreshes the physical Bronze, Silver, and Gold tables (Component 02), while these two YAML files act as static, Git-versioned contracts read by the FastMCP Python layer at runtime:

* **[`ontology_tools.py`](../../ontology_tools.py) (Metadata Discovery):** Reads `ontology.yaml` via `load_ontology()` and exposes `list_domains_and_tables()` so agents and engineers can inspect domains, owners, grain, and `source_ref` lineage **without touching raw tables or scanning `INFORMATION_SCHEMA`**.
* **[`metric_tools.py`](../../metric_tools.py) (Governed Execution):** Loads `consumption_metrics.yaml` into the in-memory `CATALOG` dictionary and enforces the metric and dimension allow-list inside `query_governed_metric()` against `semantic_gold.mart_revenue_summary` **before** any BigQuery client call is made.
* **[`audit_logger.py`](../../audit_logger.py) (Observability):** Records every tool call (both discovery and execution) with latency, status (`SUCCESS`/`ERROR`), and any error message to `semantic_gold.agent_audit_log` (or `.audit_fallback.jsonl` when offline).

### Business-to-Technical Traceability (Enterprise Lineage View)

```mermaid
flowchart LR
    subgraph RET["return_rate_pct Lineage"]
        direction LR
        R_YAML["return_rate_pct<br/>(consumption_metrics.yaml)"]
        R_TOOL["metric_tools.py<br/>query_governed_metric()"]
        R_GOLD["semantic_gold.mart_revenue_summary<br/>(returned_orders / total_orders)"]
        R_SLV["semantic_silver.fct_orders<br/>(has_return_ticket)"]
        R_BRZ["semantic_bronze.raw_return_tickets<br/>+ stg_orders (ontology.yaml)"]
        R_YAML --> R_TOOL --> R_GOLD --> R_SLV --> R_BRZ
    end

    subgraph MAR["gross_margin_pct Lineage"]
        direction LR
        M_YAML["gross_margin_pct<br/>(consumption_metrics.yaml)"]
        M_TOOL["metric_tools.py<br/>query_governed_metric()"]
        M_GOLD["semantic_gold.mart_revenue_summary<br/>(gross_margin / gross_revenue)"]
        M_SLV["semantic_silver.fct_order_items"]
        M_BRZ["semantic_bronze.stg_order_items<br/>+ dim_products"]
        M_YAML --> M_TOOL --> M_GOLD --> M_SLV --> M_BRZ
    end
```

### Discovery vs. Execution Comparison

| Tool Module | Reads Contract | Exposed Function | Touches BigQuery? | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **`ontology_tools.py` (Discovery)** | `ontology.yaml` | `list_domains_and_tables()` | **No** (static YAML read; logs to audit sink) | Discovers business domains, owners, grain, and `source_ref` lineage without scanning `INFORMATION_SCHEMA` or raw tables. |
| **`metric_tools.py` (Execution)** | `consumption_metrics.yaml` | `list_approved_metrics()`, `query_governed_metric()` | **Yes** — only after allow-list validation against `semantic_gold.mart_revenue_summary` | Lists approved KPIs and executes deterministic, allow-listed aggregations with fail-fast `ValueError` checks. |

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

## Architect & Developer Guide: Designing & Developing `ontology.yaml`

### 1. Modeling Domains, Ownership, Grain, and Medallion Lineage
[`ontology.yaml`](../../ontology.yaml) is the semantic map served to agents and engineers via [`ontology_tools.py`](../../ontology_tools.py) (`load_ontology()` → `list_domains_and_tables()`). It is intentionally decoupled from SQL execution so discovery remains safe and fast:

* **Domains (`sources.<domain_key>`):** Group related tables by business boundary (`erp_order_core`, `crm_customer_catalog`, `web_clickstream_telemetry`, `unstructured_return_tickets`). This lets `list_domains_and_tables()` return structured context without scanning BigQuery `INFORMATION_SCHEMA`.
* **Ownership (`owner`):** Every domain names a steward team (e.g., `ERP Engineering Team`, `Customer Support & QA Team`) so schema changes and data-quality incidents route to the right reviewers in PRs.
* **Grain (`grain`):** Declares the uniqueness key of each table (`order_id`, `id`, `ticket_id`). Documenting grain prevents accidental fan-out joins in Silver/Gold SQLX models.
* **Source Reference & Lineage (`source_ref`):** Anchors every logical table to its physical BigQuery reference (`bigquery-public-data.thelook_ecommerce.*` for declared public sources, `semantic_bronze.raw_return_tickets` for landed support tickets), tracing upstream origin into Bronze staging views, Silver conformed tables, and Gold serving marts.
* **Runtime Discovery (`ontology_tools.py`):** `load_ontology()` reads `config.ONTOLOGY_PATH` with `yaml.safe_load()` (returning `{}` if missing). `list_domains_and_tables()` returns the full mapping and records latency and status (`SUCCESS`/`ERROR`) via `audit_logger.log_tool_call()`.

### 2. How `raw_return_tickets` Relates to Return Metrics
Unlike the five `thelook_ecommerce` tables (which flow through Bronze `stg_*` views), `raw_return_tickets` connects support narratives directly into the conformed layer and drives the governed `return_rate_pct` KPI:

1. **Ontology Entry:** Registered under `unstructured_return_tickets` with `source_ref: "semantic_bronze.raw_return_tickets"`, `grain: ticket_id`, and columns `ticket_id`, `order_id`, `customer_feedback_text`, and `ticket_created_at`.
2. **Silver Conformance (`fct_orders.sqlx`):** Bypasses a `stg_*` view and left-joins directly onto `stg_orders` by `order_id`, deduplicating to the latest ticket (`ARRAY_AGG(customer_feedback_text ORDER BY ticket_created_at DESC LIMIT 1)`), setting `has_return_ticket` (`BOOLEAN`) and `return_ticket_feedback` (`STRING`).
3. **Gold Aggregation (`mart_revenue_summary.sqlx`):** Counts distinct orders where `o.status = 'Returned' OR o.has_return_ticket` as `returned_orders`.
4. **Governed Metric (`consumption_metrics.yaml`):** `return_rate_pct` divides `SUM(returned_orders)` by `NULLIF(SUM(total_orders), 0)` so return-ticket signals automatically flow into executive KPIs without exposing verbatim customer feedback text to raw ad-hoc queries.

### 3. Exact Fields & Steps for Adding or Updating Ontology Entries in a PR
Each table entry under `sources.<domain_key>.tables` must include:

```yaml
sources:
  <domain_key>:
    description: "<Business boundary description>"
    owner: "<Owning team name>"
    tables:
      - name: <logical_table_name>
        source_ref: "<project_or_dataset.schema.table>"
        grain: <primary_key_column>
        description: "<Table purpose and lifecycle>"
        columns:
          - name: <column_name>
            type: <INTEGER | STRING | FLOAT | TIMESTAMP>
            description: "<Column meaning and FK/nullable notes>"
```

**PR Workflow:**
1. Confirm the physical source or Dataform declaration exists under `dataform/definitions/semantic_bronze/` (Component 01/02).
2. Add or update the domain/table block in [`ontology.yaml`](../../ontology.yaml) with accurate `owner`, `source_ref`, `grain`, and `columns`.
3. Bump `version` at the top of `ontology.yaml` if making breaking renames or adding a new domain.
4. Run `python3 -m pytest -v tests/test_contracts.py` locally and verify YAML parsing passes in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).
5. Open a PR for review by the domain `owner` listed in the file.

---

## Architect & Developer Guide: Designing & Developing `consumption_metrics.yaml` (`v2.0.0`)

### 1. Why Execution Is Restricted to `mart_revenue_summary` & 4 Allowed Dimensions
* **Single Governed Serving Target (`mart_revenue_summary`):** Binding `source_view: semantic-demo-519320.semantic_gold.mart_revenue_summary` ensures every metric is computed over pre-joined, pre-aggregated Silver/Gold facts (`fct_orders`, `fct_order_items`, `dim_products`, `dim_users`). AI agents can never query raw `thelook_ecommerce` tables, `raw_return_tickets`, or Silver PII fields (`email`, `first_name`, `last_name`).
* **Strict Dimension Allow-List (`category`, `brand`, `country`, `order_date`):** Restricting `group_by` to the exact 4 conformed dimensions in `mart_revenue_summary` prevents SQL injection, blocks non-existent or high-cardinality free-text groupings, guarantees consistent rollups across all 5 metrics, and matches the `COALESCE` defaults defined in `mart_revenue_summary.sqlx` (`'Uncategorized'`, `'Unbranded'`, `'Unknown'`).

### 2. Divide-by-Zero Protection with `NULLIF`
Ratio KPIs use `NULLIF(..., 0)` so zero-revenue or zero-order slices return `NULL` instead of crashing the BigQuery job with a division-by-zero error:

* **`gross_margin_pct`:** `ROUND((SUM(gross_margin) / NULLIF(SUM(gross_revenue), 0)) * 100, 2)`
* **`return_rate_pct`:** `ROUND((SUM(returned_orders) / NULLIF(SUM(total_orders), 0)) * 100, 2)`

Developers adding any new percentage, rate, or ratio metric must wrap the denominator in `NULLIF(<expr>, 0)`.

### 3. Sample Metric Entry
Follow this exact structure when proposing a new governed metric under `metrics:` in [`consumption_metrics.yaml`](../../consumption_metrics.yaml):

```yaml
  average_order_value:
    description: "Average gross revenue per distinct order: SUM(gross_revenue) / SUM(total_orders)."
    sql_expr: "ROUND(SUM(gross_revenue) / NULLIF(SUM(total_orders), 0), 2)"
    allowed_dimensions: [category, brand, country, order_date]
```

*(Note: `average_order_value` is shown as an illustrative template only; the active `v2.0.0` contract contains exactly 5 approved metrics.)*

### 4. Runtime Loading & Fail-Fast Enforcement (`metric_tools.py`)
At module import time, [`metric_tools.py`](../../metric_tools.py) executes:
* `_load_metrics_catalog()` reads `config.METRICS_PATH` (`consumption_metrics.yaml`) and extracts `data.get("metrics", {})` into the in-memory `CATALOG` dictionary.
* When `query_governed_metric(metric_name, group_by, limit=10)` is called:
  1. Checks `if metric_name not in CATALOG:` → raises `ValueError(f"Unapproved metric: {metric_name}")`.
  2. Checks `if group_by not in spec["allowed_dimensions"]:` → raises `ValueError(f"Dimension '{group_by}' is not allowed for {metric_name}")`.
  3. Only **after** both checks pass does it clamp `limit` (`max(1, min(int(limit), 100))`), build the SQL against `config.SOURCE_TABLE`, and call `_get_bq_client().query(sql).result()`.
  4. On rejection, `audit_logger.log_tool_call()` logs `status="ERROR"` with the exception message, and **zero BigQuery calls** are executed (verified by the mocked `_get_bq_client` tests in [`tests/test_contracts.py`](../../tests/test_contracts.py)).

### 5. Verify Column Alignment Between `consumption_metrics.yaml` and `mart_revenue_summary`
Run this check before opening a PR to confirm every `allowed_dimensions` value and column referenced inside `sql_expr` exists in [`dataform/definitions/gold/mart_revenue_summary.sqlx`](../../dataform/definitions/gold/mart_revenue_summary.sqlx):

```bash
python3 -c "
import re, yaml
from pathlib import Path

cfg = yaml.safe_load(Path('consumption_metrics.yaml').read_text(encoding='utf-8'))
sqlx = Path('dataform/definitions/gold/mart_revenue_summary.sqlx').read_text(encoding='utf-8')

# Extract documented output columns from the Dataform config { columns: { ... } } block
col_block = re.search(r'columns:\s*\{(.*?)\}', sqlx, re.S)
mart_cols = set(re.findall(r'^\s*([a-z_]+)\s*:', col_block.group(1), re.M))
sql_keywords = {'ROUND', 'SUM', 'NULLIF', 'COUNT', 'AVG', 'MIN', 'MAX', 'IF', 'COALESCE'}

for name, spec in cfg['metrics'].items():
    bad_dims = set(spec['allowed_dimensions']) - mart_cols
    expr_ids = set(re.findall(r'\b([a-z_][a-z0-9_]*)\b', spec['sql_expr'])) - sql_keywords
    bad_cols = expr_ids - mart_cols
    assert not bad_dims, f'{name}: unaligned dimensions {bad_dims}'
    assert not bad_cols, f'{name}: unaligned sql_expr columns {bad_cols}'
    print(f'OK: {name} -> dims={sorted(spec[\"allowed_dimensions\"])}, cols={sorted(expr_ids)}')
"
```

*(When connected to BigQuery, you can also verify the materialized schema directly via `bq show --schema --format=prettyjson semantic-demo-519320:semantic_gold.mart_revenue_summary`.)*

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
