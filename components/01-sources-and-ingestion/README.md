# Component 01: Sources & Ingestion (HLD & LLD)

[← Back to Main Repository](../../README.md) · [Architecture Overview](../../docs/architecture.md) · [System LLD](../../docs/lld.md)

---

## High-Level Design (HLD)

![Component 01: Sources & Ingestion — High-Level Design (HLD)](../../docs/images/component-01-hld.png)

### 1. Purpose & Scope
This component establishes the enterprise source boundary inside Google Cloud BigQuery (`semantic-demo-519320`, `US` multi-region). It brings structured e-commerce data, web telemetry, and support ticket records into the platform while isolating upstream schemas from AI agents and downstream KPI logic.

### 2. Three-Plane HLD Breakdown

| Plane | Components | Responsibility |
| :--- | :--- | :--- |
| **Source Data Boundary** | E-Commerce Core (`orders`, `order_items`, `users`, `products`), Web Telemetry (`events`), Support Tickets (`raw_return_tickets`) | Supplies raw relational, event, and ticketed source data without exposing it to end users or LLMs. |
| **Federation & Landing Plane** | Dataform Source Declarations (`type: "declaration"`), Bronze Landing Space (`semantic_bronze`), Ticket Ingestion Stream (`raw_return_tickets`) | Reads `bigquery-public-data.thelook_ecommerce` in place (zero data duplication) and lands ticket records for conformance. |
| **Medallion Boundary & Downstream** | `semantic_bronze` (staging views), `semantic_silver` (conformed facts & dims), AI/Agent Isolation rule | Standardizes naming and types in Bronze, conforms and joins support tickets in Silver, and blocks direct source access from FastMCP and Gemini. |

### 3. Architectural Flow

```mermaid
flowchart LR
    subgraph EXT["External / Source Boundary"]
        ERP["ERP / Order Core<br/>thelook_ecommerce:<br/>orders · order_items"]
        CRM["CRM / Catalog<br/>thelook_ecommerce:<br/>users · products"]
        WEB["Web Telemetry<br/>thelook_ecommerce:<br/>events"]
        SUP["Support Tickets<br/>raw_return_tickets"]
    end

    subgraph GCP["BigQuery (semantic-demo-519320, US)"]
        DF["Dataform Source Declarations<br/>(dataform/definitions/)"]
        BRZ["semantic_bronze<br/>(Staging Views)"]
        SLV["semantic_silver<br/>(Conformed Layer)"]
    end

    ERP --> DF
    CRM --> DF
    WEB --> DF
    DF -->|"In-place read (no CSV copy)"| BRZ
    SUP -->|"Direct feed"| SLV
```

### 4. Architectural Governance Principles
* **Zero Duplicate Storage:** Public BigQuery datasets (`thelook_ecommerce`) are declared in place via Dataform rather than copied into redundant staging tables or CSV extracts.
* **Decoupled Source Boundary:** Upstream source tables do not connect directly to BI dashboards, FastMCP tools, or Gemini prompts.
* **Region Locked (`US` Multi-Region):** Project `semantic-demo-519320` matches the location of `bigquery-public-data.thelook_ecommerce` to avoid cross-region data movement and egress costs.
* **AI / Agent Isolation:** FastMCP and Gemini are restricted to `semantic_gold.mart_revenue_summary`; direct queries against source tables are blocked.
* **Auditability:** Downstream tool activity is tracked in BigQuery (`semantic_gold.agent_audit_log`, `type: "operations"`).

---

## Low-Level Design (LLD)

![Component 01: Sources & Ingestion — Low-Level Design (LLD)](../../docs/images/component-01-lld.png)

### 1. Source Inventory & Routing Matrix

| Source Group | Origin / Dataset | Source Table | Data Shape | Target Layer | Downstream Object |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ERP / Order Core** | `bigquery-public-data.thelook_ecommerce` | `orders` | Structured | `semantic_bronze` | `stg_orders` |
| **ERP / Order Core** | `bigquery-public-data.thelook_ecommerce` | `order_items` | Structured | `semantic_bronze` | `stg_order_items` |
| **CRM / Catalog** | `bigquery-public-data.thelook_ecommerce` | `users` | Structured | `semantic_bronze` | `stg_users` |
| **CRM / Catalog** | `bigquery-public-data.thelook_ecommerce` | `products` | Structured | `semantic_bronze` | `stg_products` |
| **Web Telemetry** | `bigquery-public-data.thelook_ecommerce` | `events` | Event / telemetry | `semantic_bronze` | `stg_events` |
| **Support Tickets** | Landing table | `raw_return_tickets` | Ticketed records | `semantic_silver` | Joined into conformed layer |

### 2. Source Declaration Pattern (Dataform)
Inside [`../../dataform/definitions/`](../../dataform/definitions/), each public source is declared with `type: "declaration"` rather than copied into a physical table:

```sqlx
config {
  type: "declaration",
  database: "bigquery-public-data",
  schema: "thelook_ecommerce",
  name: "orders"
}
```
*(The same declaration pattern applies to `order_items`, `users`, `products`, and `events`.)*

### 3. Boundary Rules & Constraints
* **No business logic:** No KPI formulas, currency conversions, return-rate math, or multi-table joins happen in Component 01.
* **No AI access:** The FastMCP control plane (`metric_tools.py`) has no allow-list entries pointing to `bigquery-public-data.thelook_ecommerce` or `raw_return_tickets`.
* **Region lock:** Project `semantic-demo-519320` operates in the `US` multi-region, matching `bigquery-public-data.thelook_ecommerce` to avoid cross-region egress fees.

### 4. Failure Modes & Controls

| Condition | Impact | Mitigation / Check |
| :--- | :--- | :--- |
| Public dataset unavailable or renamed | Dataform compile/run fails at staging edge | Caught before downstream marts refresh; verify with `bq ls bigquery-public-data:thelook_ecommerce`. |
| `raw_return_tickets` missing in project | Silver join fails | Verify table presence via `bq ls` before running Dataform. |
| Upstream schema change (column rename/drop) | Breaks staging view compilation | Isolated to `semantic_bronze` declarations/views; caught in `.github/workflows/ci.yml` on Node.js 24. |

### 5. Verify It Yourself
1. Confirm access to the public e-commerce dataset in Cloud Shell:
   ```bash
   bq ls bigquery-public-data:thelook_ecommerce
   ```
2. Confirm the Bronze dataset exists in your project:
   ```bash
   bq ls semantic_bronze
   ```
3. Preview sample rows from a source table:
   ```bash
   bq query --use_legacy_sql=false '
   SELECT *
   FROM `bigquery-public-data.thelook_ecommerce.orders`
   LIMIT 5
   '
   ```
4. To add a new source later, declare the table in `dataform/definitions/` and register its business entity and lineage in [`../../ontology.yaml`](../../ontology.yaml) (Component 03).

---

**Next Stage →** [Component 02: Medallion Pipeline (Dataform & BigQuery)](../02-medallion-pipeline-dataform/README.md)
