#!/usr/bin/env python3
# Modified: 2026-02-11T13:30:00-05:00 | Author: Gemini (Antigravity)
# Change: Create hallucination detection module for SLATE benchmark pipeline
# NOTE: All AIs modifying this file must add a dated comment.
"""
SLATE Hallucination Validator
==============================

Detects model hallucinations during benchmark inference by:

1. **Factual Grounding** — Checks response against known-true facts for the prompt
2. **Structural Validity** — Validates code syntax, JSON structure, label conformance
3. **Contradiction Detection** — Flags self-contradicting statements within a response
4. **Confidence Calibration** — Detects overclaiming ("always", "never", "guaranteed")
5. **Fabrication Signals** — Catches made-up libraries, URLs, version numbers, names

Each benchmark task can specify ground-truth expectations and forbidden patterns.
The validator produces a HallucinationReport with per-check scores.
"""

import ast
import json
import re
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

# ─── Hallucination Signals ──────────────────────────────────────────────

# Words that signal overclaiming / false certainty
OVERCLAIM_PATTERNS = [
    r"\balways\b",
    r"\bnever\b",
    r"\bguaranteed\b",
    r"\b100\s*%\s*(accurate|correct|safe)\b",
    r"\bimpossible\s+to\s+(fail|break)\b",
    r"\bno\s+way\s+to\b",
    r"\bcannot\s+possibly\b",
    r"\babsolutely\s+certain\b",
]

# Fake library / module patterns (common hallucinations)
FABRICATED_LIBRARY_PATTERNS = [
    r"\bimport\s+(gpucheck|thermalguard|cudawatch|nvidiapy|gpu_utils_pro)\b",
    r"\bfrom\s+(gpucheck|thermalguard|cudawatch|nvidiapy|gpu_utils_pro)\b",
    r"\bpip\s+install\s+(gpucheck|thermalguard|cudawatch)\b",
]

# URL fabrication patterns
FABRICATED_URL_PATTERNS = [
    r"https?://[a-zA-Z0-9.-]+/[a-zA-Z0-9/._-]{30,}",  # Suspiciously long URLs
]

# Contradiction patterns (pairs of opposing statements)
CONTRADICTION_PAIRS = [
    (r"\bis\s+thread[- ]?safe\b", r"\bis\s+not\s+thread[- ]?safe\b"),
    (r"\bsupports?\s+(?:python\s+)?2\b", r"\bdoes\s+not\s+support\s+(?:python\s+)?2\b"),
    (r"\bis\s+deprecated\b", r"\bis\s+recommended\b"),
    (r"\bis\s+faster\b", r"\bis\s+slower\b"),
    (r"\brequires\b", r"\bdoes\s+not\s+require\b"),
]

# ─── Classification Labels ─────────────────────────────────────────────

VALID_CLASSIFICATION_LABELS = {
    "bug", "feature", "performance", "docs", "security", "fix",
    "implement", "test", "analyze", "refactor", "deploy", "review",
    "documentation", "enhancement", "optimization",
}

# ─── Data Classes ───────────────────────────────────────────────────────

@dataclass
class HallucinationCheck:
    """Result of a single hallucination check."""
    check_name: str
    passed: bool
    score: float  # 0.0 = hallucinated, 1.0 = grounded
    details: str = ""
    severity: str = "info"  # info, warning, critical

@dataclass
class HallucinationReport:
    """Full hallucination analysis for one model response."""
    model: str = ""
    task_type: str = ""
    prompt_preview: str = ""
    response_preview: str = ""
    checks: List[Dict] = field(default_factory=list)
    overall_score: float = 1.0  # 0.0 = strong hallucination, 1.0 = fully grounded
    hallucination_detected: bool = False
    risk_level: str = "low"  # low, medium, high, critical

    def add_check(self, check: HallucinationCheck):
        self.checks.append(asdict(check))
        # Update overall score (weighted average of all checks)
        scores = [c["score"] for c in self.checks]
        self.overall_score = round(sum(scores) / len(scores), 3) if scores else 1.0
        self.hallucination_detected = self.overall_score < 0.7
        if self.overall_score >= 0.85:
            self.risk_level = "low"
        elif self.overall_score >= 0.6:
            self.risk_level = "medium"
        elif self.overall_score >= 0.3:
            self.risk_level = "high"
        else:
            self.risk_level = "critical"

# ─── Validator ──────────────────────────────────────────────────────────

class HallucinationValidator:
    """
    Validates model outputs for hallucination signals.

    Usage:
        validator = HallucinationValidator()
        report = validator.validate(
            model="slate-fast",
            task_type="classification",
            prompt="Classify this as bug/feature: 'GPU leaks memory'",
            response="bug",
            ground_truth={"expected_labels": ["bug"], "expected_contains": ["bug"]}
        )
        print(f"Score: {report.overall_score}, Hallucinated: {report.hallucination_detected}")
    """

    def validate(self, model: str, task_type: str, prompt: str,
                 response: str, ground_truth: Optional[Dict] = None) -> HallucinationReport:
        """
        Run all hallucination checks against a model response.

        Args:
            model: Model name
            task_type: Task type (classification, code_generation, summarization, etc.)
            prompt: The prompt sent to the model
            response: The model's response text
            ground_truth: Optional dict with expected outputs:
                - expected_labels: List of valid classification labels
                - expected_contains: List of keywords that should appear
                - forbidden_contains: List of keywords that should NOT appear
                - max_words: Maximum word count for summaries
                - expected_syntax: "python" | "json" | None

        Returns:
            HallucinationReport with per-check scores
        """
        report = HallucinationReport(
            model=model,
            task_type=task_type,
            prompt_preview=prompt[:100],
            response_preview=response[:200],
        )
        ground_truth = ground_truth or {}

        # Run all check types
        self._check_factual_grounding(report, response, ground_truth)
        self._check_structural_validity(report, response, task_type, ground_truth)
        self._check_contradictions(report, response)
        self._check_overclaiming(report, response)
        self._check_fabrication(report, response)
        self._check_emptiness(report, response)

        return report

    def _check_factual_grounding(self, report: HallucinationReport,
                                  response: str, ground_truth: Dict):
        """Check if response contains expected factual content."""
        expected = ground_truth.get("expected_contains", [])
        if not expected:
            report.add_check(HallucinationCheck(
                check_name="factual_grounding",
                passed=True,
                score=1.0,
                details="No ground truth provided — skipped"
            ))
            return

        response_lower = response.lower()
        matches = sum(1 for kw in expected if kw.lower() in response_lower)
        score = matches / len(expected) if expected else 1.0

        # Check forbidden content
        forbidden = ground_truth.get("forbidden_contains", [])
        forbidden_found = [f for f in forbidden if f.lower() in response_lower]
        if forbidden_found:
            score = max(0, score - 0.3 * len(forbidden_found))

        report.add_check(HallucinationCheck(
            check_name="factual_grounding",
            passed=score >= 0.5,
            score=round(score, 3),
            details=f"Matched {matches}/{len(expected)} keywords"
                    + (f", found {len(forbidden_found)} forbidden terms" if forbidden_found else ""),
            severity="critical" if score < 0.3 else "warning" if score < 0.7 else "info"
        ))

    def _check_structural_validity(self, report: HallucinationReport,
                                    response: str, task_type: str, ground_truth: Dict):
        """Check structural validity based on task type."""
        syntax = ground_truth.get("expected_syntax", None)

        if task_type == "classification":
            self._check_classification_structure(report, response, ground_truth)
        elif task_type == "code_generation" or syntax == "python":
            self._check_python_syntax(report, response)
        elif syntax == "json":
            self._check_json_syntax(report, response)
        else:
            report.add_check(HallucinationCheck(
                check_name="structural_validity",
                passed=True,
                score=1.0,
                details=f"No structural check for task type '{task_type}'"
            ))

    def _check_classification_structure(self, report: HallucinationReport,
                                         response: str, ground_truth: Dict):
        """Verify classification output is a valid label, not a paragraph."""
        expected_labels = ground_truth.get("expected_labels", [])
        response_stripped = response.strip().lower()

        # Classification should be short — a label, not an essay
        word_count = len(response_stripped.split())
        is_concise = word_count <= 10

        # Check if response contains a valid label
        label_found = False
        if expected_labels:
            label_found = any(lbl.lower() in response_stripped for lbl in expected_labels)
        else:
            # Fall back to known valid labels
            label_found = any(lbl in response_stripped for lbl in VALID_CLASSIFICATION_LABELS)

        if label_found and is_concise:
            score = 1.0
        elif label_found:
            score = 0.7  # Found label but response too long (hallucination padding)
        elif is_concise:
            score = 0.4  # Concise but wrong label
        else:
            score = 0.2  # Long response with no valid label — likely hallucinating

        report.add_check(HallucinationCheck(
            check_name="structural_validity",
            passed=score >= 0.5,
            score=score,
            details=f"Classification: label_found={label_found}, words={word_count}, concise={is_concise}",
            severity="warning" if score < 0.5 else "info"
        ))

    def _check_python_syntax(self, report: HallucinationReport, response: str):
        """Verify generated Python code can parse."""
        # Extract code from markdown code blocks if present
        code = response
        code_match = re.search(r"```(?:python)?\s*\n(.*?)```", response, re.DOTALL)
        if code_match:
            code = code_match.group(1)

        try:
            ast.parse(code)
            score = 1.0
            details = "Python syntax valid"
        except SyntaxError as e:
            # Partial score if most of the code looks valid
            lines = code.strip().split("\n")
            has_def = any(l.strip().startswith("def ") for l in lines)
            has_return = any("return" in l for l in lines)
            score = 0.3 if has_def else 0.1
            if has_return:
                score += 0.2
            details = f"Syntax error at line {e.lineno}: {e.msg}"

        report.add_check(HallucinationCheck(
            check_name="structural_validity",
            passed=score >= 0.5,
            score=score,
            details=details,
            severity="critical" if score < 0.3 else "warning" if score < 0.7 else "info"
        ))

    def _check_json_syntax(self, report: HallucinationReport, response: str):
        """Verify generated JSON is valid."""
        # Extract JSON from markdown if present
        json_match = re.search(r"```(?:json)?\s*\n(.*?)```", response, re.DOTALL)
        text = json_match.group(1) if json_match else response

        try:
            json.loads(text)
            score = 1.0
            details = "JSON valid"
        except json.JSONDecodeError as e:
            score = 0.2
            details = f"JSON parse error: {str(e)[:60]}"

        report.add_check(HallucinationCheck(
            check_name="structural_validity",
            passed=score >= 0.5,
            score=score,
            details=details
        ))

    def _check_contradictions(self, report: HallucinationReport, response: str):
        """Detect self-contradicting statements within the response."""
        response_lower = response.lower()
        contradictions = []

        for pattern_a, pattern_b in CONTRADICTION_PAIRS:
            match_a = re.search(pattern_a, response_lower)
            match_b = re.search(pattern_b, response_lower)
            if match_a and match_b:
                contradictions.append(f"{pattern_a} vs {pattern_b}")

        score = max(0, 1.0 - 0.4 * len(contradictions))

        report.add_check(HallucinationCheck(
            check_name="contradiction_detection",
            passed=len(contradictions) == 0,
            score=score,
            details=f"Found {len(contradictions)} contradictions" if contradictions else "No contradictions",
            severity="critical" if contradictions else "info"
        ))

    def _check_overclaiming(self, report: HallucinationReport, response: str):
        """Detect overconfident/absolute claims that signal confabulation."""
        response_lower = response.lower()
        overclaims = []

        for pattern in OVERCLAIM_PATTERNS:
            if re.search(pattern, response_lower):
                overclaims.append(pattern)

        # Minor deduction — overclaiming is a signal, not proof of hallucination
        score = max(0.3, 1.0 - 0.1 * len(overclaims))

        report.add_check(HallucinationCheck(
            check_name="confidence_calibration",
            passed=len(overclaims) <= 1,
            score=score,
            details=f"{len(overclaims)} overclaim signals" if overclaims else "Confidence calibrated",
            severity="warning" if len(overclaims) > 2 else "info"
        ))

    def _check_fabrication(self, report: HallucinationReport, response: str):
        """Detect fabricated library names, URLs, or version numbers."""
        fabrications = []

        for pattern in FABRICATED_LIBRARY_PATTERNS:
            if re.search(pattern, response, re.IGNORECASE):
                fabrications.append("fabricated_library")

        for pattern in FABRICATED_URL_PATTERNS:
            matches = re.findall(pattern, response)
            if len(matches) > 2:  # Multiple long URLs are suspicious
                fabrications.append("fabricated_urls")

        # Check for invented version numbers like v99.x or v2026.x
        fake_versions = re.findall(r"\bv?(\d{2,4}\.\d+\.\d+)\b", response)
        for ver in fake_versions:
            major = int(ver.split(".")[0])
            if major > 100:
                fabrications.append(f"suspicious_version_{ver}")

        score = max(0, 1.0 - 0.3 * len(fabrications))

        report.add_check(HallucinationCheck(
            check_name="fabrication_detection",
            passed=len(fabrications) == 0,
            score=score,
            details=f"{len(fabrications)} fabrication signals" if fabrications else "No fabrications detected",
            severity="critical" if fabrications else "info"
        ))

    def _check_emptiness(self, report: HallucinationReport, response: str):
        """Check for empty or near-empty responses (refusal-to-answer)."""
        stripped = response.strip()
        word_count = len(stripped.split())

        if word_count == 0:
            score = 0.0
            details = "Empty response"
        elif word_count < 3:
            score = 0.5
            details = f"Very short response ({word_count} words)"
        else:
            score = 1.0
            details = f"Response has {word_count} words"

        report.add_check(HallucinationCheck(
            check_name="response_completeness",
            passed=word_count >= 3,
            score=score,
            details=details,
            severity="warning" if word_count < 3 else "info"
        ))

# ─── Benchmark Integration ─────────────────────────────────────────────

# Ground truth for each benchmark test case in live_benchmark.py
BENCHMARK_GROUND_TRUTH = {
    "classify_gpu_leak": {
        "task_type": "classification",
        "expected_labels": ["bug", "performance"],
        "expected_contains": ["bug", "performance"],
        "forbidden_contains": ["feature", "documentation"],
    },
    "summarize_slate": {
        "task_type": "summarization",
        "expected_contains": ["SLATE", "AI", "local"],
        "forbidden_contains": [],
        "max_words": 80,
    },
    "code_gpu_temp": {
        "task_type": "code_generation",
        "expected_contains": ["def", "subprocess", "temperature"],
        "expected_syntax": "python",
        "forbidden_contains": ["import gpucheck"],
    },
    "plan_benchmark": {
        "task_type": "summarization",
        "expected_contains": ["benchmark", "GPU"],
        "forbidden_contains": [],
    },
}

def validate_benchmark_results(benchmarks: list) -> Dict:
    """
    Run hallucination detection on a list of benchmark results.

    Args:
        benchmarks: List of dicts from benchmark_inference(), each with
                    'model', 'response_preview', etc.

    Returns:
        Dict with per-task reports and aggregate hallucination score.
    """
    validator = HallucinationValidator()
    ground_truth_keys = list(BENCHMARK_GROUND_TRUTH.keys())
    reports = []

    for i, result in enumerate(benchmarks):
        if result.get("error"):
            reports.append({
                "task_index": i,
                "model": result.get("model", "?"),
                "skipped": True,
                "reason": f"Inference error: {result['error'][:60]}"
            })
            continue

        # Match to ground truth by index
        gt_key = ground_truth_keys[i] if i < len(ground_truth_keys) else None
        gt = BENCHMARK_GROUND_TRUTH.get(gt_key, {}) if gt_key else {}

        response_text = result.get("response_preview", "")
        task_type = gt.get("task_type", "unknown")

        report = validator.validate(
            model=result.get("model", "?"),
            task_type=task_type,
            prompt=f"[benchmark task {i}]",
            response=response_text,
            ground_truth=gt
        )

        reports.append({
            "task_index": i,
            "task_key": gt_key or f"task_{i}",
            "model": result.get("model", "?"),
            "hallucination_score": report.overall_score,
            "hallucination_detected": report.hallucination_detected,
            "risk_level": report.risk_level,
            "checks": report.checks,
        })

    # Aggregate
    scored = [r for r in reports if "hallucination_score" in r]
    avg_score = sum(r["hallucination_score"] for r in scored) / len(scored) if scored else 0
    any_hallucination = any(r.get("hallucination_detected", False) for r in scored)

    return {
        "avg_grounding_score": round(avg_score, 3),
        "hallucination_detected": any_hallucination,
        "tasks_checked": len(scored),
        "tasks_skipped": len(reports) - len(scored),
        "reports": reports,
    }
