# Modified: 2026-02-11T02:35:00-05:00 | Author: Gemini (Antigravity) | Change: Fix API mismatches
# Expanded: 2026-02-11 | Author: Claude Opus 4.6 | Change: Add dataclass property, color propagation, inventory, export, and error path tests
# Other AIs: include your own timestamp when modifying this file.

import pytest
import json
from unittest.mock import patch, MagicMock
from pathlib import Path
from slate.slate_brand import SLATEBrand, BrandAsset, TokenValidation, BrandReport, ANSI


# ── Existing tests ────────────────────────────────────────────────────

@pytest.fixture
def brand_engine():
    return SLATEBrand()

def test_init(brand_engine):
    assert isinstance(brand_engine.tokens, dict)
    assert isinstance(brand_engine.config, dict)

def test_load_tokens(brand_engine):
    tokens = brand_engine._load_tokens()
    assert isinstance(tokens, dict)
    assert len(tokens) > 0

def test_validate_tokens_css(brand_engine):
    """validate_tokens_css takes no arguments -- reads from known paths."""
    validation_result = brand_engine.validate_tokens_css()
    assert isinstance(validation_result, TokenValidation)
    assert validation_result.total_tokens >= 0
    assert validation_result.matched >= 0
    assert isinstance(validation_result.missing, list)

def test_generate_report(brand_engine):
    report = brand_engine.generate_report()
    assert isinstance(report, BrandReport)
    assert isinstance(report.timestamp, str)
    assert isinstance(report.assets, list)
    assert isinstance(report.token_validations, list)
    assert report.logo_count >= 0
    assert report.theme_count >= 0
    assert report.pages_branded >= 0
    assert report.overall_health in ["unknown", "excellent", "good", "fair", "poor"]


# ── BrandAsset.status property ────────────────────────────────────────

def test_brand_asset_status_missing():
    asset = BrandAsset(name="test", path="x", exists=False)
    assert asset.status == "missing"

def test_brand_asset_status_empty():
    asset = BrandAsset(name="test", path="x", exists=True, size_bytes=5)
    assert asset.status == "empty"

def test_brand_asset_status_ok():
    asset = BrandAsset(name="test", path="x", exists=True, size_bytes=1024)
    assert asset.status == "ok"


# ── TokenValidation properties ────────────────────────────────────────

def test_token_validation_consistent_true():
    tv = TokenValidation(source="a", target="b", total_tokens=5, matched=5, missing=[])
    assert tv.consistent is True

def test_token_validation_consistent_false():
    tv = TokenValidation(source="a", target="b", total_tokens=5, matched=3, missing=["x", "y"])
    assert tv.consistent is False

def test_token_validation_percentage_full():
    tv = TokenValidation(source="a", target="b", total_tokens=10, matched=10)
    assert tv.percentage == 100.0

def test_token_validation_percentage_partial():
    tv = TokenValidation(source="a", target="b", total_tokens=10, matched=7)
    assert tv.percentage == 70.0

def test_token_validation_percentage_zero_tokens():
    tv = TokenValidation(source="a", target="b", total_tokens=0, matched=0)
    assert tv.percentage == 100.0  # 0/0 case defaults to 100%


# ── validate_primary_color ────────────────────────────────────────────

def test_validate_primary_color_returns_dict(brand_engine):
    result = brand_engine.validate_primary_color()
    assert isinstance(result, dict)
    assert "design-tokens.json" in result

def test_validate_primary_color_detects_presence(brand_engine):
    """Primary color from tokens dict should always be found in design-tokens.json."""
    result = brand_engine.validate_primary_color()
    # If tokens are loaded, the primary color must be in its own source
    if brand_engine.tokens:
        assert result["design-tokens.json"] is True


# ── inventory_assets ──────────────────────────────────────────────────

def test_inventory_assets_returns_list(brand_engine):
    assets = brand_engine.inventory_assets()
    assert isinstance(assets, list)
    assert len(assets) > 0
    assert all(isinstance(a, BrandAsset) for a in assets)

def test_inventory_assets_has_token_category(brand_engine):
    assets = brand_engine.inventory_assets()
    categories = {a.category for a in assets}
    assert "tokens" in categories


# ── _load_tokens / _load_config error handling ────────────────────────

def test_load_tokens_missing_file():
    """Brand engine gracefully handles missing tokens file."""
    with patch("slate.slate_brand.TOKENS_JSON") as mock_path:
        mock_path.exists.return_value = False
        engine = SLATEBrand.__new__(SLATEBrand)
        result = engine._load_tokens()
    assert result == {}

def test_load_config_missing_file():
    """Brand engine gracefully handles missing config file."""
    with patch("slate.slate_brand.CONFIG_JSON") as mock_path:
        mock_path.exists.return_value = False
        engine = SLATEBrand.__new__(SLATEBrand)
        result = engine._load_config()
    assert result == {}

def test_load_tokens_corrupt_json(tmp_path):
    """Brand engine handles corrupt JSON without crashing."""
    bad_file = tmp_path / "design-tokens.json"
    bad_file.write_text("{{{not json", encoding="utf-8")
    with patch("slate.slate_brand.TOKENS_JSON", bad_file):
        engine = SLATEBrand.__new__(SLATEBrand)
        result = engine._load_tokens()
    assert result == {}


# ── validate_tokens_css with missing CSS ──────────────────────────────

def test_validate_tokens_css_missing_css_file():
    """When CSS file is missing, validation reports it."""
    with patch("slate.slate_brand.TOKENS_CSS") as mock_css:
        mock_css.exists.return_value = False
        engine = SLATEBrand()
        result = engine.validate_tokens_css()
    assert "CSS file not found" in result.missing


# ── export_report_json ────────────────────────────────────────────────

def test_export_report_json_structure(brand_engine):
    report = brand_engine.export_report_json()
    assert "timestamp" in report
    assert "overall_health" in report
    assert "primary_color" in report
    assert "assets" in report
    assert "token_sync" in report
    assert isinstance(report["assets"], list)

def test_export_report_json_serializable(brand_engine):
    """Report must be JSON-serializable without errors."""
    report = brand_engine.export_report_json()
    serialized = json.dumps(report)
    assert len(serialized) > 10


# ── _c static colorizer ──────────────────────────────────────────────

def test_colorize_known_color():
    result = SLATEBrand._c("primary", "hello")
    assert "hello" in result
    assert ANSI["reset"] in result

def test_colorize_unknown_color():
    result = SLATEBrand._c("nonexistent_color", "text")
    assert "text" in result