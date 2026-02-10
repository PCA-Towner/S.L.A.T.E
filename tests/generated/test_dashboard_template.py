import sys
import pytest
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent.parent.resolve()

sys.path.append(str(WORKSPACE_ROOT))

from dashboard_template import build_template, _svg_to_data_uri, SlateDesignTokens, SlateLogoGenerator, GeometricPatternGenerator

def test_build_template():
    """Test if build_template returns a string."""
    template = build_template()
    assert isinstance(template, str)

def test_svg_to_data_uri():
    """Test if _svg_to_data_uri returns a data URI string."""
    svg_string = "<svg>Test SVG</svg>"
    data_uri = _svg_to_data_uri(svg_string)
    assert "data:image/svg+xml;base64," in data_uri

def test_generate_tokens():
    """Test if SlateDesignTokens.generate_tokens returns a dictionary with expected keys."""
    tokens = SlateDesignTokens.generate_tokens("dark")
    expected_keys = [
        "--sl-font-sans", "--sl-bg-root", "--sl-text-primary", "--sl-accent-primary",
        "--sl-accent-secondary", "--sl-border-radius"
    ]
    assert all(key in tokens for key in expected_keys)

def test_generate_logo_icon():
    """Test if SlateLogoGenerator.generate returns an SVG string."""
    logo_svg = SlateLogoGenerator.generate(48, "icon")
    assert "<svg" in logo_svg

def test_geometric_pattern_generator():
    """Test if GeometricPatternGenerator.constellation_grid returns an SVG string."""
    constellation_svg = GeometricPatternGenerator.constellation_grid(1920, 1080, 60, seed=42)
    assert "<svg" in constellation_svg

@pytest.mark.skipif(not Path("dashboard_template.py").is_file(), reason="dashboard_template.py not found")
def test_imports():
    """Test if imports are successful."""
    try:
        import dashboard_template
    except ImportError:
        pytest.fail("Imports failed")

if __name__ == "__main__":
    pytest.main()