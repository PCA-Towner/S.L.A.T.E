# Modified: 2026-02-11T02:33:00-05:00 | Author: Gemini (Antigravity) | Change: Rewrite to match actual API
# Previous test called _detect_patterns (doesn't exist) and analyze_codebase(dict) (doesn't exist).
# Actual API: scan_file(Path) returns list[AttributionIssue], generate_report() returns str.
# Other AIs: include your own timestamp when modifying this file.

import pytest
from pathlib import Path
from slate.slate_attribution_analyzer import AttributionAnalyzer, AttributionIssue, AttributionReport


def test_detect_external_patterns(tmp_path):
    """scan_file detects stackoverflow references."""
    test_file = tmp_path / "example.py"
    test_file.write_text(
        "# This function was copied from https://stackoverflow.com/questions/12345\n"
        "def example_function():\n"
        "    pass\n"
    )
    analyzer = AttributionAnalyzer()
    analyzer.workspace_root = tmp_path
    issues = analyzer.scan_file(test_file)
    assert len(issues) >= 1
    so_issues = [i for i in issues if "stackoverflow" in i.issue_type]
    assert len(so_issues) >= 1
    assert so_issues[0].file_path == "example.py"


def test_detect_ai_attribution_patterns(tmp_path):
    """scan_file tracks AI attribution markers."""
    test_file = tmp_path / "ai_file.py"
    test_file.write_text(
        "# Modified: 2026-02-10 | Author: Claude\n"
        "# Author: Gemini (Antigravity)\n"
        "def ai_generated_function():\n"
        "    pass\n"
    )
    analyzer = AttributionAnalyzer()
    analyzer.workspace_root = tmp_path
    analyzer.scan_file(test_file)
    # AI attributions are tracked in the report, not returned as issues
    assert len(analyzer.report.ai_attributions) >= 1


def test_generate_report(tmp_path):
    """generate_report returns a string report."""
    test_file = tmp_path / "example.py"
    test_file.write_text(
        "# Copied from https://stackoverflow.com/questions/12345\n"
        "def example_function():\n"
        "    pass\n"
    )
    analyzer = AttributionAnalyzer()
    analyzer.workspace_root = tmp_path
    analyzer.scan_file(test_file)
    analyzer.report.files_scanned = 1
    analyzer.report.issues = analyzer.scan_file(test_file)
    if analyzer.report.issues:
        analyzer.report.status = "issues_found"
    report_text = analyzer.generate_report()
    assert isinstance(report_text, str)
    assert "Attribution" in report_text


def test_attribution_issue_dataclass():
    """AttributionIssue stores correct fields."""
    issue = AttributionIssue(
        file_path="test.py",
        line_number=42,
        issue_type="stackoverflow",
        description="Stack Overflow reference",
        snippet="# copied from SO",
    )
    assert issue.file_path == "test.py"
    assert issue.line_number == 42
    assert issue.severity == "info"  # default


def test_attribution_report_defaults():
    """AttributionReport has correct defaults."""
    report = AttributionReport()
    assert report.files_scanned == 0
    assert report.status == "clean"
    assert report.issues == []