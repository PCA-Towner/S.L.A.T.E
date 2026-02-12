# test_copilot_dispatch.py

import pytest
from slate.copilot_dispatch import (
    cmd_classify,
    cmd_plan,
    cmd_review,
    _print_header,
    _print_footer,
)

@pytest.fixture
def router_mock(mocker):
    return mocker.Mock()

def test_cmd_classify(router_mock, capsys):
    args = ["write unit tests"]
    cmd_classify(router_mock, args)
    captured = capsys.readouterr()
    assert "[SLATE-DISPATCH] cmd=classify model=slate-fast cost=$0.00" in captured.out
    assert "CATEGORY: test" in captured.out

def test_cmd_plan(router_mock, capsys):
    args = ["write unit tests"]
    cmd_plan(router_mock, args)
    captured = capsys.readouterr()
    assert "[SLATE-DISPATCH] cmd=plan model=slate-planner cost=$0.00" in captured.out
    assert "1." in captured.out

def test_cmd_review(router_mock, capsys):
    args = ["def foo(): pass"]
    cmd_review(router_mock, args)
    captured = capsys.readouterr()
    assert "[SLATE-DISPATCH] cmd=review model=slate-review cost=$0.00" in captured.out