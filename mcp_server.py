from pathlib import Path
import yaml
from fastmcp import FastMCP
from google.cloud import bigquery

mcp = FastMCP("SemanticLayerDemo")

CONFIG_PATH = Path(__file__).parent / "consumption_metrics.yaml"
with CONFIG_PATH.open("r", encoding="utf-8") as f:
    CATALOG = yaml.safe_load(f)["metrics"]

client = bigquery.Client(project="semantic-demo-519320")


@mcp.tool()
def list_approved_metrics() -> dict:
    """List governed metrics, business definitions, and allowed dimensions."""
    return CATALOG


@mcp.tool()
def query_governed_metric(metric_name: str, group_by: str, limit: int = 10) -> dict:
    """Execute a governed metric grouped by an allowed dimension."""
    if metric_name not in CATALOG:
        raise ValueError(f"Unapproved metric: {metric_name}")

    spec = CATALOG[metric_name]
    if group_by not in spec["allowed_dimensions"]:
        raise ValueError(f"Dimension '{group_by}' is not allowed for {metric_name}")

    safe_limit = max(1, min(int(limit), 100))
    sql = f"""
        SELECT
          {group_by} AS dimension_value,
          {spec['sql_expr']} AS metric_value
        FROM `semantic-demo-519320.semantic_demo.v_sales_enriched`
        GROUP BY {group_by}
        ORDER BY metric_value DESC
        LIMIT {safe_limit}
    """
    rows = [dict(row) for row in client.query(sql).result()]
    return {
        "metric": metric_name,
        "definition": spec["description"],
        "group_by": group_by,
        "rows": rows,
    }


if __name__ == "__main__":
    mcp.run()