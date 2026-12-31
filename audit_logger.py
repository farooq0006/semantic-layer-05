from datetime import datetime, timezone
import json
import uuid
import config


def log_tool_call(
    tool_name: str,
    request_payload: dict,
    status: str,
    latency_ms: int,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    estimated_cost_usd: float = 0.0,
    error_message: str | None = None,
) -> dict:
    record = {
        "event_id": str(uuid.uuid4()),
        "event_timestamp": datetime.now(timezone.utc).isoformat(),
        "tool_name": tool_name,
        "request_payload": json.dumps(request_payload, default=str),
        "status": status,
        "latency_ms": int(latency_ms),
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "estimated_cost_usd": float(estimated_cost_usd),
        "error_message": error_message,
    }

    if config.ENABLE_BQ_AUDIT and config.WAREHOUSE_TARGET == "bigquery":
        try:
            from google.cloud import bigquery

            bq_client = bigquery.Client(project=config.GCP_PROJECT_ID)
            job_config = bigquery.LoadJobConfig(
                write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
            )
            job = bq_client.load_table_from_json(
                [record],
                config.BQ_AUDIT_TABLE,
                job_config=job_config,
            )
            job.result()
            return {"logged_to": config.BQ_AUDIT_TABLE, "event_id": record["event_id"]}
        except Exception:
            pass  # Fall back cleanly when running offline or before table creation

    with config.AUDIT_FALLBACK_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return {"logged_to": str(config.AUDIT_FALLBACK_PATH), "event_id": record["event_id"]}
