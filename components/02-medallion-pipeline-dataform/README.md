# Component 02: Medallion Pipeline (Dataform & BigQuery)

[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)

---

## What / Why / How

* **What:** A version-controlled Dataform SQLX (`dataformCoreVersion: 3.4.0`) medallion pipeline inside Google BigQuery (`semantic-demo-519320`, `US` multi-region) that transforms raw e-commerce sources and support tickets across three governed layers:
  * **Bronze (`semantic_bronze`):** 5 staging views (`stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events`), 6 source declarations (`src_*`), and the `raw_return_tickets` landing table.
  * **Silver (`semantic_silver`):** 5 conformed tables (`dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events`) integrating structured e-commerce data with `raw_return_tickets`.
  * **Gold (`semantic_gold`):** 2 serving marts (`mart_revenue_summary`, `mart_customer_funnel`) and 1 persistent operations table (`agent_audit_log`).
* **Why:** Separating raw staging, entity conformance, and metric-ready aggregation prevents duplicated business logic, isolates upstream schema churn from AI agents, and ensures historical audit logs survive full pipeline refreshes.
* **How:** Source tables in `bigquery-public-data.thelook_ecommerce` are declared in place via `type: "declaration"` (zero duplicate storage). Dataform compiles SQLX dependencies (`${ref(...)}`) in DAG order on Node.js 24 in CI and materializes Bronze views, Silver conformed tables, and Gold marts/operations tables.

### Inputs & Outputs

| Direction | Location | Objects |
| :--- | :--- | :--- |
| **Inputs** | `bigquery-public-data.thelook_ecommerce` | `orders`, `order_items`, `users`, `products`, `inventory_items`, `events` |
| **Inputs (Raw Landing)** | `semantic-demo-519320.semantic_bronze` | `raw_return_tickets` (feeds directly into Silver `fct_orders`) |
| **Outputs (Bronze)** | `semantic-demo-519320.semantic_bronze` | `stg_orders`, `stg_order_items`, `stg_products`, `stg_users`, `stg_events` |
| **Outputs (Silver)** | `semantic-demo-519320.semantic_silver` | `dim_users`, `dim_products`, `fct_orders`, `fct_order_items`, `fct_web_events` |
| **Outputs (Gold)** | `semantic-demo-519320.semantic_gold` | `mart_revenue_summary` *(active governed target)*, `mart_customer_funnel`, `agent_audit_log` |

---

## High-Level Design (HLD)

### Architectural Flow

```mermaid
flowchart LR
    subgraph SRC["Sources (Declared in Place)"]
        E_ORD["thelook_ecommerce<br/>orders · order_items"]
        E_CRM["thelook_ecommerce<br/>users · products · inventory_items"]
        E_WEB["thelook_ecommerce<br/>events"]
        TKT["semantic_bronze<br/>raw_return_tickets"]
    end

    subgraph BRZ["Bronze (semantic_bronze · Views)"]
        STG_O["stg_orders · stg_order_items"]
        STG_C["stg_users · stg_products"]
        STG_E["stg_events"]
    end

    subgraph SLV["Silver (semantic_silver · Tables)"]
        DIMS["dim_users · dim_products"]
        FCT_O["fct_orders<br/>(+ has_return_ticket)"]
        FCT_OI["fct_order_items<br/>(+ gross_margin)"]
        FCT_E["fct_web_events"]
    end

    subgraph GLD["Gold (semantic_gold · Serving & Audit)"]
        M_REV["mart_revenue_summary<br/>(Active AI Serving Target)"]
        M_FUN["mart_customer_funnel"]
        AUD["agent_audit_log<br/>(type: operations)"]
    end

    E_ORD --> STG_O
    E_CRM --> STG_C
    E_WEB --> STG_E

    STG_O --> FCT_O
    TKT -->|"Direct feed (no stg_* view)"| FCT_O
    STG_O --> FCT_OI
    STG_C --> DIMS
    DIMS --> FCT_OI
    STG_E --> FCT_E

    FCT_O & FCT_OI & DIMS --> M_REV
    FCT_E & DIMS --> M_FUN
```

### Layer Responsibilities

| Layer | BigQuery Dataset | Materialization | Responsibility |
| :--- | :--- | :--- | :--- |
| **Configuration** | [`dataform/workflow_settings.yaml`](../../dataform/workflow_settings.yaml) | Config | Pins `defaultProject: semantic-demo-519320`, `defaultDataset: semantic_gold`, `defaultLocation: US`, `dataformCoreVersion: 3.4.0`. |
| **Bronze** | `semantic_bronze` | Views (`stg_*`) + Table (`raw_return_tickets`) | Standardizes column naming and data types without business logic or multi-table joins. |
| **Silver** | `semantic_silver` | Tables (`dim_*`, `fct_*`) | Conforms master dimensions and facts; enriches orders with return tickets (`has_return_ticket`, `return_ticket_feedback`) and computes item-level `gross_margin`. |
| **Gold** | `semantic_gold` | Tables (`mart_*`) + Operations (`agent_audit_log`) | Serves pre-aggregated business marts and preserves immutable observability logs across pipeline re-runs. |

---

## Low-Level Design (LLD)

### 1. Dataform Model Inventory

#### Bronze (`dataform/definitions/semantic_bronze/`)
* **Source declarations (`type: "declaration"`):** `src_orders.sqlx`, `src_order_items.sqlx`, `src_users.sqlx`, `src_products.sqlx`, `src_inventory_items.sqlx`, `src_events.sqlx`
* **Staging views:** `stg_orders.sqlx`, `stg_order_items.sqlx`, `stg_products.sqlx`, `stg_users.sqlx`, `stg_events.sqlx`
* **Raw support ticket landing table (`type: "table"`):** `raw_return_tickets.sqlx` (`ticket_id`, `order_id`, `customer_feedback_text`, `ticket_created_at`)

#### Silver (`dataform/definitions/semantic_silver/`)

| Model | Grain / Key | Key Logic & Upstream References |
| :--- | :--- | :--- |
| `dim_users.sqlx` | `user_id` | Conformed customer dimension from `stg_users`. |
| `dim_products.sqlx` | `product_id` | Conformed product dimension from `stg_products` (provides `cost`, `category`, `brand`). |
| `fct_orders.sqlx` | `order_id` | Left joins `stg_orders` with deduplicated `raw_return_tickets` (latest ticket per `order_id` via `ARRAY_AGG`), adding `has_return_ticket` and `return_ticket_feedback`. |
| `fct_order_items.sqlx` | `order_item_id` | Left joins `stg_order_items` with `dim_products`, computing `gross_margin = sale_price - p.cost`. |
| `fct_web_events.sqlx` | Event stream | Conformed clickstream facts from `stg_events`. |

#### Gold (`dataform/definitions/gold/`)

| Model | Type | Grain / Partitioning | Key Columns |
| :--- | :--- | :--- | :--- |
| `mart_revenue_summary.sqlx` *(active governed target)* | `table` | `(order_date, category, brand, country)` | `order_date`, `category`, `brand`, `country`, `total_orders`, `total_items`, `gross_revenue`, `gross_margin`, `returned_orders` |
| `mart_customer_funnel.sqlx` | `table` | `(event_date, country, event_type)` | `event_date`, `country`, `event_type`, `total_events`, `unique_sessions`, `unique_users` |
| `agent_audit_log.sqlx` | `operations` (`hasOutput: true`) | Partitioned by `DATE(event_timestamp)`, clustered by `tool_name, status` | `event_id`, `event_timestamp`, `tool_name`, `request_payload`, `status`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `estimated_cost_usd`, `error_message` |

### 2. Key Design Decisions
* **Zero Duplicate ETL:** Source declarations point directly to `bigquery-public-data.thelook_ecommerce` in the `US` multi-region.
* **Direct Ticket Feed to Silver:** `raw_return_tickets` bypasses a separate `stg_*` view and feeds directly into `fct_orders.sqlx`.
* **Safe Defaults in Gold:** `mart_revenue_summary.sqlx` coalesces null dimensions to `'Uncategorized'`, `'Unbranded'`, and `'Unknown'`, and marks an order as returned if `o.status = 'Returned' OR o.has_return_ticket`.
* **Idempotent Audit Persistence:** `agent_audit_log.sqlx` uses `type: "operations"` with `CREATE TABLE IF NOT EXISTS ${self()}` so repeated Dataform executions never drop historical observability records.

### 3. Error & Failure Matrix

| Condition | Detection Point | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| Missing/renamed upstream column | `dataform compile` in CI (Node.js 24) | Blocks merge before BigQuery execution | Fix staging view (`stg_*`) or source declaration. |
| `raw_return_tickets` schema drift | `fct_orders.sqlx` compilation / run | Breaks `has_return_ticket` join | Keep `ticket_id`, `order_id`, `customer_feedback_text`, `ticket_created_at` aligned with `raw_return_tickets.sqlx`. |
| Accidentally rebuilding `agent_audit_log` as `table` | Code review / Dataform config | Would overwrite historical audit logs | Keep `type: "operations"` with `CREATE TABLE IF NOT EXISTS`. |
| Region mismatch on dataset creation | BigQuery query execution | Fails cross-region join against `thelook_ecommerce` | Always provision datasets with `--location=US`. |

---

## Step-by-Step Build & Verification

### 1. Ensure Datasets Exist (`US` Multi-Region)
```bash
gcloud config set project semantic-demo-519320
bq --location=US mk --dataset semantic-demo-519320:semantic_bronze
bq --location=US mk --dataset semantic-demo-519320:semantic_silver
bq --location=US mk --dataset semantic-demo-519320:semantic_gold
```

### 2. Compile the Dataform SQLX Project Locally (Matches CI)
```bash
npx --yes @dataform/cli@3.4.0 compile --project-dir=dataform
```
*(Or from inside `dataform/`: `npx --yes @dataform/cli@3.4.0 compile` — the exact command executed on Node.js 24 in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).)*

### 3. Run the Medallion Pipeline in BigQuery
```bash
npx --yes @dataform/cli@3.4.0 run --project-dir=dataform
```

### 4. Verify Materialized Objects in Each Layer
```bash
bq ls semantic_bronze
bq ls semantic_silver
bq ls semantic_gold
```

### 5. Sanity-Check the Active Gold Serving Target & Audit Log
```bash
bq query --use_legacy_sql=false '
SELECT
  order_date,
  category,
  brand,
  country,
  total_orders,
  gross_revenue,
  gross_margin,
  returned_orders
FROM `semantic-demo-519320.semantic_gold.mart_revenue_summary`
ORDER BY gross_revenue DESC
LIMIT 5;
'

bq query --use_legacy_sql=false '
SELECT table_name, table_type
FROM `semantic-demo-519320.semantic_gold.INFORMATION_SCHEMA.TABLES`
WHERE table_name IN ("mart_revenue_summary", "mart_customer_funnel", "agent_audit_log");
'
```

---

**← Previous Stage:** [Component 01: Sources & Ingestion](../01-sources-and-ingestion/README.md) · **Next Stage →** [Component 03: Semantics & Contracts](../03-semantics-and-contracts/README.md)
