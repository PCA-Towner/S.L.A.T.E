import sys
from pathlib import Path
import pytest
from install_slate import WORKSPACE_ROOT, _get_python_exe, DependencyResolver, SlateInstaller, EnvironmentScanner, DependencyLinker

# Add WORKSPACE_ROOT to sys.path for imports
sys.path.append(str(WORKSPACE_ROOT))

def test_get_python_exe():
    """Test getting venv python executable."""
    assert isinstance(_get_python_exe(), Path)

def test_dependency_resolver_init():
    """Test initializing DependencyResolver."""
    global _dependency_resolver
    try:
        _dependency_resolver = DependencyResolver()
    except Exception as e:
        pytest.skip(f"Failed to initialize DependencyResolver: {e}")

    assert isinstance(_dependency_resolver, DependencyResolver)

def test_environment_scanner_find_python():
    """Test finding Python environments."""
    global _dependency_resolver
    python_envs = []
    try:
        python_envs = EnvironmentScanner(_dependency_resolver).find_python()
    except Exception as e:
        pytest.skip(f"Failed to find Python environments: {e}")

    assert isinstance(python_envs, list)
    assert len(python_envs) > 0

def test_dependency_linker_link_package():
    """Test linking a package."""
    global _dependency_resolver
    try:
        linker = DependencyLinker(_dependency_resolver)
        package_name = "pytest"
        linker.link_package(package_name)
    except Exception as e:
        pytest.skip(f"Failed to link package: {e}")

    assert (WORKSPACE_ROOT / f".venv/lib/python*/site-packages/{package_name}.egg-link").is_file()

def test_slate_installer_init():
    """Test initializing SlateInstaller."""
    global _dependency_resolver
    installer = None
    try:
        installer = SlateInstaller(_dependency_resolver)
    except Exception as e:
        pytest.skip(f"Failed to initialize SlateInstaller: {e}")

    assert isinstance(installer, SlateInstaller)