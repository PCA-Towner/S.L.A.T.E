# Modified: 2026-02-11T02:35:00-05:00 | Author: Gemini (Antigravity) | Change: Fix API mismatches
# Previous test called validate_tokens(json, css) but actual method is validate_tokens_css() (no args).
# Also, overall_health can be 'excellent' which wasn't in the expected set.
# Other AIs: include your own timestamp when modifying this file.

import pytest
from slate.slate_brand import SLATEBrand, BrandAsset, TokenValidation, BrandReport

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
    """validate_tokens_css takes no arguments — reads from known paths."""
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