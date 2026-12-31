# Cross-Cloud Architecture Mapping

The Git contracts (`ontology.yaml`, `consumption_metrics.yaml`) and the FastMCP control plane (`mcp_server.py`, `metric_tools.py`, `ontology_tools.py`, `context_tools.py`, `audit_logger.py`) stay cloud-agnostic. Switch environments by setting `WAREHOUSE_TARGET` (`bigquery`, `snowflake`, or `aws`).

| Layer | BigQuery / GCP (Active Demo) | Snowflake | AWS |
| --- | --- | --- | --- |
| **Git Contracts** | `ontology.yaml`, `consumption_metrics.yaml` | `ontology.yaml`, `consumption_metrics.yaml` | `ontology.yaml`, `consumption_metrics.yaml` |
| **Medallion Transforms** | Dataform SQLX (`dataform/definitions/`) | Dynamic Tables / dbt SQL | S3 + Glue / Iceberg SQL |
| **Gold Consumption** | `semantic_gold` views/tables | `SEMANTIC_GOLD` Semantic Views | Athena over Iceberg tables |
| **Observability Sink** | `semantic_gold.agent_audit_log` | `SEMANTIC_GOLD.AGENT_AUDIT_LOG` | `semantic_gold.agent_audit_log` (Iceberg) |
| **Local Fallback** | `.audit_fallback.jsonl` | `.audit_fallback.jsonl` | `.audit_fallback.jsonl` |
