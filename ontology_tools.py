import time
import yaml
import config
from audit_logger import log_tool_call


def load_ontology() -> dict:
    if not config.ONTOLOGY_PATH.exists():
        return {}
    with config.ONTOLOGY_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def list_domains_and_tables() -> dict:
    """List semantic domains, source tables, grain, and ownership from ontology.yaml."""
    start = time.perf_counter()
    try:
        ontology = load_ontology()
        latency_ms = int((time.perf_counter() - start) * 1000)
        log_tool_call("list_domains_and_tables", {}, "SUCCESS", latency_ms)
        return ontology
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        log_tool_call("list_domains_and_tables", {}, "ERROR", latency_ms, error_message=str(exc))
        raise
