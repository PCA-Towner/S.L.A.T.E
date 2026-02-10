# slate_setup_validator_test.py

import sys
import pytest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.resolve()))

from slate.slate_setup_validator import SlateSetupValidator, CheckResult

@pytest.fixture
def validator():
    return SlateSetupValidator()

def test_check_python(validator):
    """Test _check_python method."""
    validator._check_python()
    assert any(result.name == "Python version" for result in validator.results)

def test_check_git(validator):
    """Test _check_git method."""
    validator._check_git()
    assert any(result.name == "Git installation and repo state" for result in validator.results)

def test_check_venv(validator, tmp_path):
    """Test _check_venv method with temporary directory."""
    validator.workspace = tmp_path
    validator._check_venv()
    assert any(result.name == "Virtual environment (.venv)" for result in validator.results)

def test_invalid_import():
    """Test handling of import errors."""
    with pytest.raises(ImportError):
        import non_existent_module

@pytest.mark.skipif(sys.platform != 'linux', reason="GPU check requires Linux")
def test_check_gpu(validator):
    """Test _check_gpu method (Linux only)."""
    validator._check_gpu()
    assert any(result.name == "GPU detection (NVIDIA / CUDA)" for result in validator.results)

def test_check_result():
    """Test CheckResult class."""
    cr = CheckResult("Test check", "category")
    assert not cr.passed
    assert cr.message == ""
    assert cr.fix_hint == ""

    cr.ok("Check passed", detail1="value1")
    assert cr.passed
    assert cr.details == {"detail1": "value1"}

    cr.fail("Check failed", fix="fix hint", detail2="value2")
    assert not cr.passed
    assert cr.fix_hint == "fix hint"
    assert cr.details == {"detail2": "value2"}