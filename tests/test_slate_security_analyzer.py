# test_slate_security_analyzer.py

import pytest
from slate.slate_security_analyzer import SecurityIssue, SecurityReport, SecurityAnalyzer, SECRET_PATTERNS

def test_create_security_issue():
    issue = SecurityIssue("test_file.py", 10, "secret_pattern_match", "medium", "Secret found in code", "print(secret)", "CWE-522")
    assert issue.file_path == "test_file.py"
    assert issue.line_number == 10
    assert issue.issue_type == "secret_pattern_match"
    assert issue.severity == "medium"
    assert issue.description == "Secret found in code"
    assert issue.snippet == "print(secret)"
    assert issue.cwe_id == "CWE-522"

def test_create_security_report():
    report = SecurityReport()
    assert report.timestamp.startswith(datetime.now().isoformat()[:19])
    assert report.files_scanned == 0
    assert isinstance(report.issues, list)
    assert isinstance(report.summary, dict)
    assert report.status == "secure"

def test_analyze_file_with_secrets():
    analyzer = SecurityAnalyzer()
    with open("test_secret_file.py", "w") as f:
        f.write("secret_key = 'abc123'\nprint(secret_key)")
    analyzer.analyze_file("test_secret_file.py")
    assert len(analyzer.report.issues) == 1
    issue = analyzer.report.issues[0]
    assert issue.file_path == "test_secret_file.py"
    assert issue.line_number == 1
    assert issue.issue_type == "secret_pattern_match"