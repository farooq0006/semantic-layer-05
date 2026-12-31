from fastmcp import FastMCP
from metric_tools import (
    CATALOG,
    list_approved_metrics as _list_approved_metrics,
    query_governed_metric as _query_governed_metric,
)
from ontology_tools import list_domains_and_tables as _list_domains_and_tables
from context_tools import get_semantic_context as _get_semantic_context

mcp = FastMCP("SemanticLayerDemo")


@mcp.tool()
def list_approved_metrics() -> dict:
    """List governed metrics, business definitions, and allowed dimensions."""
    return _list_approved_metrics()


@mcp.tool()
def query_governed_metric(metric_name: str, group_by: str, limit: int = 10) -> dict:
    """Execute a governed metric grouped by an allowed dimension."""
    return _query_governed_metric(metric_name=metric_name, group_by=group_by, limit=limit)


@mcp.tool()
def list_domains_and_tables() -> dict:
    """List governed domains, source tables, grain, and ownership from ontology.yaml."""
    return _list_domains_and_tables()


@mcp.tool()
def get_semantic_context() -> dict:
    """Return active warehouse target, contract paths, and medallion layer metadata."""
    return _get_semantic_context()


if __name__ == "__main__":
    mcp.run()
