import time
import yaml
from google.cloud import bigquery
import config
from audit_logger import log_tool_call


def _load_metrics_catalog() -> dict:
    with config.METRICS_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("metrics", {})


CATALOG = _load_metrics_catalog()
_bq_client = None


def _get_bq_client():
    global _bq_client
    if _bq_client is None:
        _bq_client = bigquery.Client(project=config.GCP_PROJECT_ID)
    return _bq_client


def list_approved_metrics() -> dict:
    """List governed metrics, business definitions, and allowed dimensions."""
    start = time.perf_counter()
    latency_ms = int((time.perf_counter() - start) * 1000)
    log_tool_call("list_approved_metrics", {}, "SUCCESS", latency_ms)
    return CATALOG


def query_governed_metric(metric_name: str, group_by: str, limit: int = 10) -> dict:
    """Execute a governed metric grouped by an allowed dimension."""
    start = time.perf_counter()
    payload = {"metric_name": metric_name, "group_by": group_by, "limit": limit}
    try:
        if metric_name not in CATALOG:
            raise ValueError(f"Unapproved metric: {metric_name}")

        spec = CATALOG[metric_name]
        if group_by not in spec["allowed_dimensions"]:
            raise ValueError(f"Dimension '{group_by}' is not allowed for {metric_name}")

        safe_limit = max(1, min(int(limit), 100))

        if config.WAREHOUSE_TARGET != "bigquery":
            raise NotImplementedError(
                f"Live execution for WAREHOUSE_TARGET='{config.WAREHOUSE_TARGET}' is not configured yet. "
                "See docs/cross-cloud-architecture.md for Snowflake and AWS Athena adapter mapping."
            )

        sql = f"""
            SELECT
              {group_by} AS dimension_value,
              {spec['sql_expr']} AS metric_value
            FROM `{config.SOURCE_TABLE}`
            GROUP BY {group_by}
            ORDER BY metric_value DESC
            LIMIT {safe_limit}
        """
        rows = [dict(row) for row in _get_bq_client().query(sql).result()]
        latency_ms = int((time.perf_counter() - start) * 1000)
        log_tool_call("query_governed_metric", payload, "SUCCESS", latency_ms)
        return {
            "metric": metric_name,
            "definition": spec["description"],
            "group_by": group_by,
            "rows": rows,
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        log_tool_call("query_governed_metric", payload, "ERROR", latency_ms, error_message=str(exc))
        raise
