import time
import config
from audit_logger import log_tool_call


def get_semantic_context() -> dict:
    """Return active cloud target, source table, and Git contract paths."""
    start = time.perf_counter()
    result = {
        **config.get_warehouse_info(),
        "contracts": {
            "ontology": str(config.ONTOLOGY_PATH.name),
            "metrics": str(config.METRICS_PATH.name),
        },
        "medallion_layers": ["semantic_bronze", "semantic_silver", "semantic_gold"],
    }
    latency_ms = int((time.perf_counter() - start) * 1000)
    log_tool_call("get_semantic_context", {}, "SUCCESS", latency_ms)
    return result
