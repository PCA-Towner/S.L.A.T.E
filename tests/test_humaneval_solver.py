# test_humaneval_solver.py

import pytest
from slate.humaneval_solver import has_close_elements, separate_paren_groups, truncate_number, parse_nested_parens, string_xor, all_prefixes, string_sequence, count_distinct_characters

def test_has_close_elements():
    assert has_close_elements([1.0, 2.0, 3.0], 0.5) == True
    assert has_close_elements([1.0, 2.0, 3.0], 1.0) == False

def test_separate_paren_groups():
    assert separate_paren_groups("((()))") == ["((()))"]
    assert separate_paren_groups("(())(())") == ["((()))", "((()))"]

def test_truncate_number():
    assert truncate_number(3.14) == 0.14
    assert truncate_number(5) == 0.0

def test_parse_nested_parens():
    assert parse_nested_parens("((()))") == [2]
    assert parse_nested_parens("(())(())") == [2, 2]

def test_string_xor():
    assert string_xor('111', '000') == '1'
    assert string_xor('101', '010') == '1'

def test_all_prefixes():
    assert all_prefixes("abc") == ["a", "ab", "abc"]
    assert all_prefixes("") == []

def test_string_sequence():
    assert string_sequence(3) == "0 1 2"
    assert string_sequence(0) == ""

def test_count_distinct_characters():
    assert count_distinct_characters("Hello World") == 7
    assert count_distinct_characters("") == 0