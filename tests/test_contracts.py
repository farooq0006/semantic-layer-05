from pathlib import Path
import yaml
import pytest

ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT / "consumption_metrics.yaml"
ONTOLOGY_PATH = ROOT / "ontology.yaml"

EXPECTED_METRICS = {
    "total_gross_revenue",
    "total_gross_margin",
    "gross_margin_pct",
    "total_orders",
    "return_rate_pct",
}

EXPECTED_DIMENSIONS = {"category", "brand", "country", "order_date"}


def _load_yaml(path: Path) -> dict:
    assert path.exists(), f"Missing contract file: {path.name}"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict) and data, f"{path.name} is empty or not a YAML mapping"
    return data


def _extract_names(section) -> set[str]:
    if isinstance(section, dict):
        return set(section.keys())
    if isinstance(section, list):
        names = set()
        for item in section:
            if isinstance(item, str):
                names.add(item)
            elif isinstance(item, dict) and "name" in item:
                names.add(item["name"])
        return names
    return set()


def test_ontology_yaml_valid():
    data = _load_yaml(ONTOLOGY_PATH)
    assert len(data) > 0


def test_consumption_metrics_has_expected_metrics():
    data = _load_yaml(METRICS_PATH)
    raw = data.get("metrics", {})
    found = _extract_names(raw)
    missing = EXPECTED_METRICS - found
    assert not missing, f"Missing approved metrics in consumption_metrics.yaml: {missing}"


def test_consumption_metrics_has_no_duplicate_names():
    data = _load_yaml(METRICS_PATH)
    raw = data.get("metrics", [])
    if isinstance(raw, list):
        names = [item["name"] for item in raw if isinstance(item, dict) and "name" in item]
        assert len(names) == len(set(names)), f"Duplicate metric names found: {names}"


def test_allowed_dimensions_match_contract():
    data = _load_yaml(METRICS_PATH)
    raw_dims = data.get("allowed_dimensions") or data.get("dimensions") or []
    found_dims = _extract_names(raw_dims)
    if found_dims:
        missing = EXPECTED_DIMENSIONS - found_dims
        assert not missing, f"Missing expected dimensions: {missing}"


@pytest.mark.parametrize("bad_metric", ["drop_table", "arbitrary_sql", "unknown_revenue"])
def test_unapproved_metric_not_in_allowlist(bad_metric):
    data = _load_yaml(METRICS_PATH)
    approved = _extract_names(data.get("metrics", {}))
    assert bad_metric not in approved


def test_query_governed_metric_rejects_unapproved_metric_before_bq():
    from unittest.mock import patch
    import metric_tools

    with patch.object(metric_tools, "_get_bq_client") as mock_bq:
        result = metric_tools.query_governed_metric("unapproved_metric", "category")
        assert isinstance(result, dict)
        assert "error" in result or "not approved" in str(result).lower()
        mock_bq.assert_not_called()


def test_query_governed_metric_rejects_unapproved_dimension_before_bq():
    from unittest.mock import patch
    import metric_tools

    with patch.object(metric_tools, "_get_bq_client") as mock_bq:
        result = metric_tools.query_governed_metric("total_gross_revenue", "unapproved_dim")
        assert isinstance(result, dict)
        assert "error" in result or "not allowed" in str(result).lower() or "not approved" in str(result).lower()
        mock_bq.assert_not_called()
