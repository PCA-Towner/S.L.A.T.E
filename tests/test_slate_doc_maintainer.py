import pytest
from pathlib import Path
from datetime import timedelta, datetime
from unittest.mock import MagicMock, patch
from slate.slate_doc_maintainer import DocMaintainer, WORKSPACE_ROOT, STALENESS_THRESHOLD_DAYS

@pytest.fixture
def doc_maintainer():
    return DocMaintainer(WORKSPACE_ROOT)

def test_detect_stale_docs_no_sources(doc_maintainer):
    # Mock _get_latest_source_mtime to return None
    with patch.object(DocMaintainer, '_get_latest_source_mtime', return_value=None):
        stale_docs = doc_maintainer.detect_stale_docs()
        assert len(stale_docs) == 0

def test_detect_stale_docs_no_stale(doc_maintainer):
    # Mock _get_latest_source_mtime to return current time
    mock_time = datetime.now()
    with patch.object(DocMaintainer, '_get_latest_source_mtime', return_value=mock_time):
        stale_docs = doc_maintainer.detect_stale_docs()
        assert len(stale_docs) == 0

def test_detect_stale_docs_with_stale(doc_maintainer):
    # Mock _get_latest_source_mtime to return time older than STALENESS_THRESHOLD_DAYS
    mock_time = datetime.now() - timedelta(days=STALENESS_THRESHOLD_DAYS + 1)
    with patch.object(DocMaintainer, '_get_latest_source_mtime', return_value=mock_time):
        stale_docs = doc_maintainer.detect_stale_docs()
        assert len(stale_docs) > 0

def test_update_readme_sections_readme_not_found(doc_maintainer):
    # Mock README.md not found
    readme_path = doc_maintainer.workspace / "README.md"
    readme_path.unlink(missing_ok=True)
    results = doc_maintainer.update_readme_sections()
    assert "README.md not found" in results["errors"]

def test_update_readme_sections_success(doc_maintainer):
    # Mock README.md exists and update sections
    readme_path = doc_maintainer.workspace / "README.md"
    content = "# Test\n- Service count: 0\n- Spec count: 0\n- Tech tree progress: -\n- Recent changes:\n"
    readme_path.write_text(content, encoding="utf-8")
    results = doc_maintainer.update_readme_sections()
    assert results["updated"] is True
    assert len(results["sections_updated"]) > 0
    assert len(results["errors"]) == 0