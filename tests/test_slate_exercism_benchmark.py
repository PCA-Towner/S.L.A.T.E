# test_slate_exercism_benchmark.py

import pytest
from slate.slate_exercism_benchmark import color_code, colors

@pytest.fixture
def color_list():
    return ["red", "green", "blue"]

def test_color_code(color_list):
    assert color_code("red") == 0
    assert color_code("green") == 1
    assert color_code("blue") == 2
    with pytest.raises(ValueError):
        color_code("yellow")

def test_colors():
    assert colors() == ["red", "green", "blue"]

def test_color_code_case_insensitive(color_list):
    assert color_code("RED") == 0
    assert color_code("GREEN") == 1
    assert color_code("BLUE") == 2