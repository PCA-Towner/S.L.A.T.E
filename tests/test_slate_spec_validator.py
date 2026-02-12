# test_slate_spec_validator.py

import pytest
from pathlib import Path
from slate.slate_spec_validator import SpecValidator

@pytest.fixture
def validator():
    return SpecValidator()

def test_scan_all_specs_empty_dir(validator):
    validator.specs_dir = Path("empty_dir")
    results = validator.scan_all_specs()
    assert len(results) == 0

def test_scan_all_specs_no_specs(validator):
    validator.specs_dir = Path("no_specs_dir")
    results = validator.scan_all_specs()
    assert len(results) == 1
    assert results[0]['spec_id'] == 'no_specs'
    assert results[0]['has_spec'] is False

def test_scan_all_specs_with_specs(validator):
    validator.specs_dir = Path("with_specs_dir")
    results = validator.scan_all_specs()
    assert len(results) == 2
    assert results[0]['spec_id'] == 'spec1'
    assert results[0]['has_spec'] is True
    assert results[1]['spec_id'] == 'spec2'
    assert results[1]['has_spec'] is True

def test_update_spec_statuses(validator):
    validator.specs_dir = Path("update_status_dir")
    results = validator.update_spec_statuses()
    assert results['spec1']['status'] == 'planned'
    assert results['spec2']['status'] == 'implementing'