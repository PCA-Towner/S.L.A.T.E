# tests/test_slate_dashboard_server.py

import sys
import pytest
from pathlib import Path
from agents.slate_dashboard_server import WORKSPACE_ROOT, OLLAMA_URL, CHROMADB_URL, FOUNDRY_URL, LMSTUDIO_URL, K8S_MODE

sys.path.insert(0, str(WORKSPACE_ROOT))

# Assuming the module has a public function named `get_system_status`
def test_get_system_status():
    """Test get_system_status function returns expected data structure."""
    # Arrange
    from agents.slate_dashboard_server import get_system_status  # noqa: F401

    # Act
    result = get_system_status()

    # Assert
    assert isinstance(result, dict)
    assert "orchestrator" in result
    assert "runner" in result
    assert "workflows" in result
    assert "tasks" in result

def test_normalize_host():
    """Test _normalize_host function handles different input formats."""
    # Arrange
    from agents.slate_dashboard_server import _normalize_host  # noqa: F401

    # Act & Assert
    assert _normalize_host("http://example.com") == "http://example.com"
    assert _normalize_host("https://example.com") == "https://example.com"
    assert _normalize_host("example.com") == "http://example.com"
    assert _normalize_host("127.0.0.1:8080") == "http://127.0.0.1:8080"

def test_k8s_mode_env_var():
    """Test K8S_MODE is correctly set based on environment variable."""
    # Arrange
    os.environ["SLATE_K8S"] = "true"
    from agents.slate_dashboard_server import K8S_MODE  # noqa: F401

    # Act & Assert
    assert K8S_MODE is True

    # Reset env var for other tests
    del os.environ["SLATE_K8S"]

def test_import_errors():
    """Test module imports gracefully handle missing dependencies."""
    # Arrange
    import pytest  # noqa: F401

    # Act & Assert with pytest.skip
    with pytest.raises(ImportError):
        from agents.slate_dashboard_server import MISSING_IMPORT  # noqa: F401, B905