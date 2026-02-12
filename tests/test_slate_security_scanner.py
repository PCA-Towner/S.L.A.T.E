# test_slate_security_scanner.py

import pytest
from slate.slate_security_scanner import SecurityFinding, WORKSPACE_ROOT, SCAN_DIRS

def test_security_finding_init():
    finding = SecurityFinding("test_rule", "HIGH", "test_file.py", 10, "Test message", "security")
    assert finding.rule_id == "test_rule"
    assert finding.severity == "HIGH"
    assert finding.file == "test_file.py"
    assert finding.line == 10
    assert finding.message == "Test message"
    assert finding.category == "security"
    assert not finding.auto_fixable
    assert not finding.fixed

def test_security_finding_to_dict():
    finding = SecurityFinding("test_rule", "HIGH", "test_file.py", 10, "Test message", "security")
    assert finding.to_dict() == {
        'rule_id': 'test_rule',
        'severity': 'HIGH',
        'file': 'test_file.py',
        'line': 10,
        'message': 'Test message',
        'category': 'security',
        'auto_fixable': False,
        'fixed': False
    }

def test_security_finding_add():
    findings = SecurityFinding("test_rule", "HIGH", "test_file.py", 10, "Test message", "security")
    findings.add(SecurityFinding("test_rule_2", "MEDIUM", "test_file_2.py", 5, "Another Test message", "code_quality"))
    assert len(findings.findings) == 2
    assert findings.total_findings == 2
    assert findings.high == 1
    assert findings.medium == 1

# Add more tests for other functionalities like scanning directories, etc.