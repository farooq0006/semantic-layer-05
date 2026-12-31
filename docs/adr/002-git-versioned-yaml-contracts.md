# ADR-002: Git-Versioned YAML Contracts for Metrics & Ontology

- **Status:** Accepted
- **Date:** 2026-12-31

## Context
Semantic definitions and lineage metadata often drift when buried inside application code, BI workbooks, or system prompts.

## Decision
Store canonical entity/lineage definitions in `ontology.yaml` and approved metrics (`v2.0.0`) in `consumption_metrics.yaml` inside Git. Validate both files automatically via PyYAML in `.github/workflows/ci.yml` alongside Dataform SQLX compilation on Node.js 24 (`@dataform/cli@3.4.0`).

## Consequences
- **Positive:** Every metric change is peer-reviewed via pull requests, version-controlled, and validated before reaching `main`.
- **Trade-off:** Slight deployment overhead compared to editing definitions in a UI, offset by stronger governance.
