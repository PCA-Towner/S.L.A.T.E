# test_dmi_patterns.py

import pytest
from slate.dmi_patterns import (
    DEEP_MAGIC_IMPORTS,
    EMPIRICAL_MAGIC_IMPORTS,
    HEAVY_WIZARDRY_IMPORTS,
)

def test_deep_magic_imports():
    assert DEEP_MAGIC_IMPORTS.match("import sympy") is not None
    assert DEEP_MAGIC_IMPORTS.match("from scipy.fft import fft") is not None
    assert DEEP_MAGIC_IMPORTS.match("import numpy.linalg") is not None
    assert DEEP_MAGIC_IMPORTS.match("import galois") is not None

def test_empirical_magic_imports():
    assert EMPIRICAL_MAGIC_IMPORTS.match("import struct") is not None
    assert EMPIRICAL_MAGIC_IMPORTS.match("from ctypes import cast") is not None
    assert EMPIRICAL_MAGIC_IMPORTS.match("from array import array") is not None
    assert EMPIRICAL_MAGIC_IMPORTS.match("import mmap") is None  # Negative test

def test_heavy_wizardry_imports():
    assert HEAVY_WIZARDRY_IMPORTS.match("import ctypes") is not None
    assert HEAVY_WIZARDRY_IMPORTS.match("from pycuda import compiler") is not None
    assert HEAVY_WIZARDRY_IMPORTS.match("import win32api") is not None
    assert HEAVY_WIZARDRY_IMPORTS.match("import resource") is not None

if __name__ == "__main__":
    pytest.main()