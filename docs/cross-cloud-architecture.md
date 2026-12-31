# Cross-Cloud Architecture Mapping

![Cross-Cloud Governed Semantic Layer Architecture](images/cross-cloud-architecture.png)

The Git contracts (`ontology.yaml`, `consumption_metrics.yaml`) and the FastMCP control plane (`mcp_server.py`, `metric_tools.py`, `ontology_tools.py`, `context_tools.py`, `audit_logger.py`) stay cloud-agnostic. Switch environments by setting `WAREHOUSE_TARGET` (`bigquery`, `snowflake`, or `aws`).

---

## Target Backend Matrix (`WAREHOUSE_TARGET`)

| Layer | Google Cloud / BigQuery *(Active Demo)* | Snowflake | AWS |
| :--- | :--- | :--- | :--- |
| **Git Contracts** | `ontology.yaml`, `consumption_metrics.yaml` | `ontology.yaml`, `consumption_metrics.yaml` | `ontology.yaml`, `consumption_metrics.yaml` |
| **Medallion Transforms** | Dataform SQLX (`dataform/definitions/`) | Dynamic Tables / dbt SQL | S3 + Glue / Iceberg SQL |
| **Gold Consumption** | `semantic_gold` views/tables (`mart_revenue_summary`) | `SEMANTIC_GOLD` Semantic Views | Athena over Iceberg tables |
| **Observability Sink** | `semantic_gold.agent_audit_log` | `SEMANTIC_GOLD.AGENT_AUDIT_LOG` | `semantic_gold.agent_audit_log` (Iceberg) |
| **Local Fallback** | `.audit_fallback.jsonl` | `.audit_fallback.jsonl` | `.audit_fallback.jsonl` |

---

## Non-Functional Requirements (NFRs) & Well-Architected Alignment

| Pillar | Architectural Control | Implementation in `semantic-layer-05` |
| :--- | :--- | :--- |
| **Security & Governance** | No arbitrary text-to-SQL or raw table exposure | `metric_tools.py` restricts queries strictly to allow-listed metrics and dimensions defined in `consumption_metrics.yaml` (v2.0.0). |
| **Reliability & Resilience** | Non-blocking observability with local fallback | `audit_logger.py` appends records asynchronously via batch load (`WRITE_APPEND`) and writes to `.audit_fallback.jsonl` if the warehouse sink is unavailable. |
| **Operational Excellence** | Contracts-as-code & automated CI validation | `.github/workflows/ci.yml` validates YAML contracts with PyYAML and compiles Dataform SQLX on Node.js 24 on every push/PR to `main`. |
| **Cost Optimization** | Pre-aggregated Gold marts prevent full-table scans | All agent metric queries target `semantic_gold.mart_revenue_summary` instead of joining Bronze/Silver tables on every prompt. |
| **Auditability** | Immutable, append-only execution trail | `agent_audit_log` is managed as a Dataform `type: "operations"` table using `CREATE TABLE IF NOT EXISTS` so pipeline re-runs preserve historical logs. |
| **Portability** | Environment-driven backend switching | `config.py` isolates `WAREHOUSE_TARGET` (`bigquery` \| `snowflake` \| `aws`) from `ontology.yaml`, `consumption_metrics.yaml`, and the Gemini agent. |

---

## Architecture Decision Summary (ADRs)

* **ADR-001 — Deterministic FastMCP Control Plane over Raw Text-to-SQL:** Prevents metric drift, hallucinated joins, and unbounded scan costs by exposing typed, allow-listed tools (`list_approved_metrics`, `query_governed_metric`) rather than raw SQL execution.
* **ADR-002 — Git-Versioned YAML Contracts:** Keeps business definitions (`ontology.yaml`, `consumption_metrics.yaml`) human-readable, peer-reviewed via pull requests, and automatically validated in CI before deployment.
* **ADR-003 — Append-Only Batch Audit Logging with Local Fallback:** Uses non-blocking batch appends (`WRITE_APPEND`) into `semantic_gold.agent_audit_log` (compatible with free-tier BigQuery) and falls back to `.audit_fallback.jsonl` during transient outages.

---

## Failure Modes & Mitigations

| Failure Scenario | Impact | Mitigation |
| :--- | :--- | :--- |
| Agent requests an unapproved metric or dimension | Potential metric drift or invalid SQL | `metric_tools.py` rejects the request before any warehouse query runs and returns the allowed catalog list. |
| Warehouse audit sink is unreachable or times out | Loss of execution telemetry or blocked agent reply | `audit_logger.py` catches write failures and appends the event locally to `.audit_fallback.jsonl` without failing the user response. |
| Invalid YAML syntax merged to `main` | Runtime control-plane startup failure | GitHub Actions (`ci.yml`) runs PyYAML validation on `ontology.yaml` and `consumption_metrics.yaml` on every PR. |
| Dataform pipeline re-run drops historical logs | Audit blindness / compliance gap | `agent_audit_log` uses `CREATE TABLE IF NOT EXISTS` inside a Dataform `operations` block rather than a destructive `table` rebuild. |
