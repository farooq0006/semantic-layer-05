import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
WAREHOUSE_TARGET = os.getenv("WAREHOUSE_TARGET", "bigquery").strip().lower()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID", "semantic-demo-519320")
BQ_GOLD_DATASET = os.getenv("BQ_GOLD_DATASET", "semantic_gold")
BQ_AUDIT_TABLE = os.getenv(
    "BQ_AUDIT_TABLE",
    f"{GCP_PROJECT_ID}.{BQ_GOLD_DATASET}.agent_audit_log",
)

# Keeps existing v_sales_enriched working until you cut over to semantic_gold
SOURCE_TABLE = os.getenv(
    "SEMANTIC_SOURCE_TABLE",
    f"{GCP_PROJECT_ID}.{BQ_GOLD_DATASET}.mart_revenue_summary",
)

ONTOLOGY_PATH = BASE_DIR / "ontology.yaml"
METRICS_PATH = BASE_DIR / "consumption_metrics.yaml"
AUDIT_FALLBACK_PATH = BASE_DIR / ".audit_fallback.jsonl"
ENABLE_BQ_AUDIT = os.getenv("ENABLE_BQ_AUDIT", "true").strip().lower() == "true"

WAREHOUSE_DIALECTS = {
    "bigquery": {
        "engine": "BigQuery / Dataform",
        "catalog": f"{GCP_PROJECT_ID}.{BQ_GOLD_DATASET}",
        "audit_sink": BQ_AUDIT_TABLE,
    },
    "snowflake": {
        "engine": "Snowflake Dynamic Tables / Semantic Views",
        "catalog": os.getenv("SNOWFLAKE_SCHEMA", "SEMANTIC_GOLD"),
        "audit_sink": os.getenv("SNOWFLAKE_AUDIT_TABLE", "SEMANTIC_GOLD.AGENT_AUDIT_LOG"),
    },
    "aws": {
        "engine": "AWS S3 / Glue / Apache Iceberg / Athena",
        "catalog": os.getenv("AWS_GLUE_DATABASE", "semantic_gold"),
        "audit_sink": os.getenv("AWS_AUDIT_TABLE", "semantic_gold.agent_audit_log"),
    },
}


def get_warehouse_info() -> dict:
    info = WAREHOUSE_DIALECTS.get(WAREHOUSE_TARGET, WAREHOUSE_DIALECTS["bigquery"])
    return {
        "warehouse_target": WAREHOUSE_TARGET,
        **info,
        "source_table": SOURCE_TABLE,
    }
