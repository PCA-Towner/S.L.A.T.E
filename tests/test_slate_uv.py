# tests/test_slate_uv.py

import pytest
from slate.slate_uv import (
    get_uv_version,
    get_lock_package_count,
    get_status,
    lock,
    sync,
    verify,
    benchmark,
)

@pytest.fixture
def mock_subprocess(mocker):
    mocker.patch('subprocess.run')

def test_get_uv_version(mock_subprocess):
    mock_subprocess.return_value.returncode = 0
    mock_subprocess.return_value.stdout = b'UV version 1.2.3\n'
    assert get_uv_version() == '1.2.3'

def test_get_lock_package_count():
    with open('uv.lock', 'w') as f:
        f.write('[["package"]\n')
        f.write('[["another package"]\n')
    assert get_lock_package_count() == 2

def test_get_status(mock_subprocess):
    mock_subprocess.side_effect = [
        (0, b'UV version 1.2.3\n'),
        (0, ''),
        (0, '[["package"]\n'),
        (0, 'True'),
        (0, 'False'),
        (0, 'False'),
    ]
    status = get_status()
    assert status.uv_installed is True
    assert status.uv_version == '1.2.3'
    assert status.lock_exists is False
    assert status.lock_packages == 0
    assert status.pyproject_exists is False
    assert status.venv_exists is False
    assert status.pip_lock_exists is False

def test_lock(mock_subprocess):
    mock_subprocess.return_value.returncode = 0
    mock_subprocess.return_value.stdout = b'Lock generated successfully\n'
    assert lock() == (True, 'Lock generated successfully')

def test_sync(mock_subprocess):
    mock_subprocess.return_value.returncode = 0
    mock_subprocess.return_value.stdout = b'Dependencies installed successfully\n'
    assert sync() == (True, 'Dependencies installed successfully')

def test_verify(mock_subprocess):
    mock_subprocess.return_value.returncode = 0
    mock_subprocess.return_value.stdout = b'Environment matches uv.lock\n'
    assert verify() == (True, 'Environment matches uv.lock')

def test_benchmark(mocker):
    mocker.patch('time.time', return_value=1.0)
    benchmark_results = benchmark()
    assert isinstance(benchmark_results, dict)

# Add more tests as needed