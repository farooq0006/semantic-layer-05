# ADR-003: Append-Only Batch Audit Logging with Local Fallback

- **Status:** Accepted
- **Date:** 2026-12-31

## Context
Enterprise AI governance requires an immutable record of every tool call (timestamp, tool name, status, latency), without blocking user responses or requiring paid streaming inserts on free-tier BigQuery.

## Decision
Use `audit_logger.py` to execute non-blocking batch loads (`load_table_from_json()` with `WRITE_APPEND`) into `semantic_gold.agent_audit_log`, managed in Dataform as a `type: "operations"` table with `CREATE TABLE IF NOT EXISTS`. If BigQuery is unavailable, fall back to appending JSONL records locally to `.audit_fallback.jsonl`.

## Consequences
- **Positive:** Compatible with BigQuery free tier, preserves historical audit logs across Dataform re-runs, and keeps agent latency decoupled from logging failures.
- **Trade-off:** Local `.audit_fallback.jsonl` entries require separate replay/ingestion if an outage occurs.
