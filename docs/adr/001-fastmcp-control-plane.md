# ADR-001: Deterministic FastMCP Control Plane over Raw Text-to-SQL

- **Status:** Accepted
- **Date:** 2026-12-31

## Context
Allowing LLMs to generate arbitrary text-to-SQL directly against warehouse tables introduces three enterprise risks: metric drift across prompts, unapproved joins / unbounded scan costs, and lack of deterministic auditability.

## Decision
Expose warehouse data to the Gemini agent (`test_agent.py`) exclusively through a modular FastMCP control plane (`mcp_server.py`, `config.py`). All metric execution runs through `metric_tools.py` using allow-listed SQL bound to `semantic_gold.mart_revenue_summary`.

## Consequences
- **Positive:** Consistent metric formulas, predictable BigQuery scan costs, and clear separation between agent reasoning and warehouse SQL.
- **Trade-off:** Adding a new metric or dimension requires updating the YAML contract rather than letting the LLM query ad hoc columns.
