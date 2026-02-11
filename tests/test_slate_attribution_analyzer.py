# Modified: Test file for slate_attribution_analyzer.py

import pytest
from slate.slate_attribution_analyzer import AttributionAnalyzer, AttributionIssue, AttributionReport


def test_detect_external_patterns():
    analyzer = AttributionAnalyzer()
    code_snippet = """
    // This function was copied from https://stackoverflow.com/questions/12345
    def example_function():
        pass
    """
    issues = analyzer._detect_patterns(code_snippet, "example.py")
    assert len(issues) == 1
    assert issues[0].issue_type == "stackoverflow"
    assert issues[0].description == "Stack Overflow reference"
    assert issues[0].file_path == "example.py"
    assert issues[0].line_number == 2


def test_detect_ai_attribution_patterns():
    analyzer = AttributionAnalyzer()
    code_snippet = """
    # Author: Claude
    # Modified: 2026-02-10
    def ai_generated_function():
        pass
    """
    issues = analyzer._detect_patterns(code_snippet, "ai_file.py")
    assert len(issues) == 1
    assert issues[0].issue_type == "ai_attribution"
    assert "AI authorship" in issues[0].description
    assert issues[0].file_path == "ai_file.py"


def test_generate_report():
    analyzer = AttributionAnalyzer()
    code_snippet = """
    // This code was copied from https://stackoverflow.com/questions/12345
    def example_function():
        pass
    """
    report = analyzer.analyze_codebase({"example.py": code_snippet})
    assert isinstance(report, AttributionReport)
    assert report.files_scanned == 1
    assert len(report.issues) == 1
    assert report.issues[0].file_path == "example.py"
    assert report.issues[0].issue_type == "stackoverflow"
    assert report.status == "issues_found"