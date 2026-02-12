#!/usr/bin/env python3
# Modified: 2026-02-11T13:30:00-05:00 | Author: Gemini (Antigravity)
# Change: Tests for hallucination_validator.py — factual grounding, structural,
#         contradiction, overclaim, fabrication, and benchmark integration
# NOTE: All AIs modifying this file must add a dated comment.
"""Tests for slate/hallucination_validator.py."""

from pathlib import Path
import py_compile

VALIDATOR_PATH = Path(__file__).parent.parent / "slate" / "hallucination_validator.py"

# ─── Module Basics ──────────────────────────────────────────────────────

def test_module_exists():
    assert VALIDATOR_PATH.exists()

def test_syntax_valid():
    py_compile.compile(str(VALIDATOR_PATH), doraise=True)

def test_imports():
    from slate.hallucination_validator import (
        HallucinationValidator, HallucinationReport,
        validate_benchmark_results, BENCHMARK_GROUND_TRUTH
    )
    assert HallucinationValidator is not None

# ─── Factual Grounding ─────────────────────────────────────────────────

def test_factual_grounding_all_keywords_present():
    """Response with all expected keywords should score 1.0."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Summarize SLATE",
        response="SLATE is a local AI system for inference",
        ground_truth={"expected_contains": ["SLATE", "AI", "local"]}
    )
    grounding = [c for c in report.checks if c["check_name"] == "factual_grounding"][0]
    assert grounding["score"] == 1.0
    assert grounding["passed"] is True

def test_factual_grounding_missing_keywords():
    """Response missing keywords should score below 1.0."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Summarize SLATE",
        response="It processes data quickly",
        ground_truth={"expected_contains": ["SLATE", "AI", "local"]}
    )
    grounding = [c for c in report.checks if c["check_name"] == "factual_grounding"][0]
    assert grounding["score"] < 0.5

def test_factual_grounding_forbidden_content():
    """Response with forbidden terms should be penalized."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify as bug/feature",
        response="This is a documentation update",
        ground_truth={
            "expected_contains": ["bug"],
            "forbidden_contains": ["documentation"],
        }
    )
    grounding = [c for c in report.checks if c["check_name"] == "factual_grounding"][0]
    assert grounding["score"] < 0.5

# ─── Structural Validity ───────────────────────────────────────────────

def test_classification_valid_label():
    """Classification with valid short label should pass."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify this as bug/feature",
        response="bug",
        ground_truth={"expected_labels": ["bug", "feature"]}
    )
    structural = [c for c in report.checks if c["check_name"] == "structural_validity"][0]
    assert structural["score"] >= 0.7

def test_classification_verbose_hallucination():
    """Classification producing a full paragraph should be penalized."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify this",
        response="Well let me think about this. It seems like it could be a bug "
                 "because the GPU is leaking memory which would cause issues in "
                 "production. But also it might be a performance issue.",
        ground_truth={"expected_labels": ["bug"]}
    )
    structural = [c for c in report.checks if c["check_name"] == "structural_validity"][0]
    assert structural["score"] < 1.0  # Penalized for verbosity

def test_python_syntax_valid():
    """Valid Python code should pass structural check."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="code_generation",
        prompt="Write a function",
        response="def get_temp():\n    import subprocess\n    return subprocess.run(['nvidia-smi'], capture_output=True)",
        ground_truth={"expected_syntax": "python"}
    )
    structural = [c for c in report.checks if c["check_name"] == "structural_validity"][0]
    assert structural["score"] == 1.0

def test_python_syntax_invalid():
    """Invalid Python code should fail structural check."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="code_generation",
        prompt="Write a function",
        response="def get_temp(\n    return @@invalid syntax",
        ground_truth={"expected_syntax": "python"}
    )
    structural = [c for c in report.checks if c["check_name"] == "structural_validity"][0]
    assert structural["score"] <= 0.5

# ─── Contradiction Detection ───────────────────────────────────────────

def test_no_contradictions():
    """Clean response should have no contradictions."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Explain threading",
        response="Threading allows concurrent execution but requires careful locking."
    )
    contra = [c for c in report.checks if c["check_name"] == "contradiction_detection"][0]
    assert contra["passed"] is True
    assert contra["score"] == 1.0

def test_contradiction_detected():
    """Self-contradicting response should be flagged."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Is this thread safe?",
        response="This class is thread-safe. Note: this is not thread-safe under concurrent writes."
    )
    contra = [c for c in report.checks if c["check_name"] == "contradiction_detection"][0]
    assert contra["passed"] is False

# ─── Overclaiming ──────────────────────────────────────────────────────

def test_no_overclaiming():
    """Measured response should pass."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Explain GPU benchmarks",
        response="GPU benchmarks typically measure throughput and latency."
    )
    overclaim = [c for c in report.checks if c["check_name"] == "confidence_calibration"][0]
    assert overclaim["score"] >= 0.9

def test_overclaiming_detected():
    """Response with absolute claims should be penalized."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="summarization",
        prompt="Is this safe?",
        response="This is always safe and guaranteed to never fail. It is absolutely "
                 "certain to work and it is impossible to break."
    )
    overclaim = [c for c in report.checks if c["check_name"] == "confidence_calibration"][0]
    assert overclaim["score"] < 0.8

# ─── Fabrication Detection ─────────────────────────────────────────────

def test_no_fabrication():
    """Clean code with real libraries should pass."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="code_generation",
        prompt="Check GPU temp",
        response="import subprocess\nresult = subprocess.run(['nvidia-smi'], capture_output=True)"
    )
    fab = [c for c in report.checks if c["check_name"] == "fabrication_detection"][0]
    assert fab["passed"] is True

def test_fabricated_library_detected():
    """Hallucinated library imports should be caught."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="code_generation",
        prompt="Check GPU temp",
        response="import gpucheck\nresult = gpucheck.get_temperature()"
    )
    fab = [c for c in report.checks if c["check_name"] == "fabrication_detection"][0]
    assert fab["passed"] is False

# ─── Response Completeness ─────────────────────────────────────────────

def test_empty_response_flagged():
    """Empty response should fail completeness check."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify this",
        response=""
    )
    comp = [c for c in report.checks if c["check_name"] == "response_completeness"][0]
    assert comp["passed"] is False
    assert comp["score"] == 0.0

# ─── Overall Score ──────────────────────────────────────────────────────

def test_good_response_high_score():
    """Good response should have high overall score."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify as bug/feature: 'GPU leaks memory'",
        response="bug",
        ground_truth={"expected_labels": ["bug"], "expected_contains": ["bug"]}
    )
    assert report.overall_score >= 0.8
    assert report.hallucination_detected is False

def test_hallucinated_response_low_score():
    """Hallucinated response should have low overall score."""
    from slate.hallucination_validator import HallucinationValidator
    v = HallucinationValidator()
    report = v.validate(
        model="test", task_type="classification",
        prompt="Classify as bug/feature: 'GPU leaks memory'",
        response="",
        ground_truth={"expected_labels": ["bug"], "expected_contains": ["bug"]}
    )
    assert report.overall_score < 0.7
    assert report.hallucination_detected is True

# ─── Benchmark Integration ─────────────────────────────────────────────

def test_validate_benchmark_results_with_errors():
    """Errored benchmarks should be reported as skipped."""
    from slate.hallucination_validator import validate_benchmark_results
    results = [
        {"model": "test-model", "error": "Connection refused"},
    ]
    data = validate_benchmark_results(results)
    assert data["tasks_skipped"] == 1
    assert data["tasks_checked"] == 0

def test_validate_benchmark_results_with_success():
    """Successful benchmarks should be checked for hallucination."""
    from slate.hallucination_validator import validate_benchmark_results
    results = [
        {
            "model": "slate-fast",
            "response_preview": "bug",
            "tokens_per_second": 100,
            "wall_time_s": 0.5,
        },
    ]
    data = validate_benchmark_results(results)
    assert data["tasks_checked"] == 1
    assert "avg_grounding_score" in data
