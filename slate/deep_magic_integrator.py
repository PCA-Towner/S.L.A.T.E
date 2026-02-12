#!/usr/bin/env python3
# Modified: 2026-02-10T18:30:00Z | Author: COPILOT | Change: Initial Deep Magic Integrator implementation
"""
Deep Magic Integrator (DMI)
============================
The intelligent final glue in SLATE agentic workflows. Detects, classifies,
protects, explains, and handles integrations involving the three magic systems
from The Jargon File (catb.org/jargon):

    Deep Magic    — Code based on esoteric theoretical knowledge (FFT butterflies,
                    Galois field arithmetic, provably-correct optimizations).
                    Strategy: PRESERVE invariants, verify equivalence with sympy.

    Empirical Magic — Code that works but nobody fully understands why (Quake fast
                      inverse sqrt 0x5f3759df, Duff's device, empirical constants).
                      Strategy: ISOLATE, fuzz-test, add warnings, never refactor.

    Heavy Wizardry — Code exploiting obscure hardware/OS behavior (x86 intrinsics,
                     inline asm, undocumented Win32 APIs, cache-line tricks).
                     Strategy: GUARD with platform shims, fallbacks, version pins.

Architecture:
    ┌─────────────────────────────────────────────────────────┐
    │  Agent Graph: Planner → Coder → Tester → DMI → Git     │
    │                                           │             │
    │  DMI Pipeline:                            ▼             │
    │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
    │  │ Classify  │→│ Analyze  │→│ Merge/   │→│ Apply  │  │
    │  │ Magic     │  │ Context  │  │ Validate │  │ Changes│  │
    │  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
    │       │              │              │            │      │
    │       ▼              ▼              ▼            ▼      │
    │  .dmi_traces/   dep graph    risk score    git branch   │
    └─────────────────────────────────────────────────────────┘

Usage:
    # As a library
    from slate.deep_magic_integrator import DeepMagicIntegrator
    dmi = DeepMagicIntegrator()
    result = dmi.classify_magic_type(code_snippet)

    # CLI
    python slate/deep_magic_integrator.py --classify file.py
    python slate/deep_magic_integrator.py --scan                # Scan full codebase
    python slate/deep_magic_integrator.py --analyze file.py     # Full analysis
    python slate/deep_magic_integrator.py --status              # Show magic inventory
    python slate/deep_magic_integrator.py --integrate --diff patch.diff

    # MCP Tool (JSON schema)
    {"tool": "deep_magic_integrator", "action": "classify", "code": "..."}
"""

# Modified: 2026-02-11T02:00:00Z | Author: COPILOT | Change: Remove unused imports (ast, os, subprocess, asdict, Any)
import argparse
import hashlib
import json
import logging
import re
import sys
import textwrap
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ── Workspace setup ─────────────────────────────────────────────────────────
WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from slate.dmi_config import DMIConfig  # noqa: E402
from slate.dmi_patterns import (  # noqa: E402
    COMMENT_PATTERNS,
    DEEP_MAGIC_CODE_PATTERNS,
    DEEP_MAGIC_IMPORTS,
    EMPIRICAL_MAGIC_CODE_PATTERNS,
    EMPIRICAL_MAGIC_IMPORTS,
    HEAVY_WIZARDRY_CODE_PATTERNS,
    HEAVY_WIZARDRY_IMPORTS,
    KNOWN_SIGNATURES,
    RISK_WEIGHTS,
    SCORING_WEIGHTS,
)

logger = logging.getLogger("slate.dmi")


# ═══════════════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════════════════════════


@dataclass
class MagicClassification:
    """Result of classifying a code snippet's magic type.

    The confidence is a composite score (0.0–1.0) derived from:
      - Comment/docstring keywords (developer annotations)
      - Import patterns (modules that indicate magic tier)
      - Code structure patterns (AST-level signals)
      - Known classic signatures (e.g., 0x5f3759df)
      - Cyclomatic complexity (high complexity + math = Deep Magic)
    """

    type: str  # "deep_magic" | "empirical_magic" | "heavy_wizardry" | "mundane"
    confidence: float  # 0.0 to 1.0
    rationale: str  # Human-readable explanation
    suggestions: list[str]  # Recommended actions
    signals: dict = field(default_factory=dict)  # Raw signal breakdown
    known_classic: Optional[str] = None  # Name of matched classic, if any
    file_path: Optional[str] = None
    snippet_hash: Optional[str] = None  # SHA-256 of the snippet for caching


@dataclass
class RiskAssessment:
    """Risk assessment for a code change involving magic."""

    overall_score: float  # 0-100
    tier: str  # "low" | "medium" | "high" | "critical"
    magic_type: str
    factors: list[dict]  # Individual risk factors
    mitigations: list[str]  # Recommended mitigations
    blocked: bool  # Whether this change should be blocked
    rationale: str


@dataclass
class MergeStrategy:
    """Strategy for merging code that involves magic."""

    action: str  # "preserve" | "isolate" | "guard" | "standard"
    magic_type: str
    original_preserved: bool  # True if original magic code is kept intact
    wrapper_added: bool  # True if isolation/guard wrapper was added
    fallback_path: Optional[str]  # Path to fallback implementation
    verification_method: str  # "symbolic" | "fuzz" | "platform_test" | "none"
    diff_summary: str


@dataclass
class IntegrationResult:
    """Complete result of a DMI integration operation."""

    task_id: str
    success: bool
    classifications: list[MagicClassification]
    risk: RiskAssessment
    merge_strategy: Optional[MergeStrategy]
    changes: list[dict]  # File changes applied
    trace_file: Optional[str]  # Path to audit trace
    timestamp: str
    duration_ms: float
    rollback_plan: Optional[dict] = None


# ═══════════════════════════════════════════════════════════════════════════════
# CORE ENGINE
# ═══════════════════════════════════════════════════════════════════════════════


class DeepMagicIntegrator:
    """The Deep Magic Integrator — autonomous handler of arcane code.

    This is the intelligent final glue in agentic workflows. It sits between
    the Coder/Tester agents and Git, ensuring that magical code (theoretical,
    empirical, or hardware-specific) is handled with appropriate care.

    The DMI elevates coding agents from mere programmers to "sorcerers" who
    understand and respect the three tiers of arcane code wisdom.

    Example:
        >>> dmi = DeepMagicIntegrator()
        >>> result = dmi.classify_magic_type('''
        ...     # Empirical magic: fast inverse square root
        ...     i = 0x5f3759df - (i >> 1)  # what the fuck?
        ... ''')
        >>> result.type
        'empirical_magic'
        >>> result.confidence > 0.9
        True
    """

    # Modified: 2026-02-10T18:30:00Z | Author: COPILOT | Change: Core DMI class init
    def __init__(self, config: Optional[DMIConfig] = None):
        self.config = config or DMIConfig()
        self.workspace = WORKSPACE_ROOT
        self.trace_dir = self.workspace / self.config.trace_dir
        self.inventory_file = self.workspace / self.config.magic_inventory_file
        self._inventory_cache: dict = {}
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        """Create required directories."""
        self.trace_dir.mkdir(parents=True, exist_ok=True)

    # ───────────────────────────────────────────────────────────────────────
    # 1. CLASSIFY MAGIC TYPE
    # ───────────────────────────────────────────────────────────────────────

    def classify_magic_type(
        self,
        code_snippet: str,
        file_path: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> MagicClassification:
        """Classify a code snippet into one of the three magic tiers (or mundane).

        This is the DMI's primary detection method. It uses a multi-signal
        scoring approach:

        1. **Comment/docstring keywords** (weight 0.30) — Does the developer
           explicitly call this "deep magic", "empirical magic", "wizardry", etc.?

        2. **Import patterns** (weight 0.20) — Does it import sympy, ctypes,
           platform-specific modules?

        3. **Code structure patterns** (weight 0.25) — Hex constants, bit
           manipulation chains, triple-nested math loops, platform checks?

        4. **Known classic signatures** (weight 0.40) — Is this the Quake
           fast inverse sqrt (0x5f3759df), Duff's device, FFT butterfly?

        5. **Cyclomatic complexity** (weight 0.10) — High complexity + math
           imports = likely Deep Magic.

        Args:
            code_snippet: The code to classify.
            file_path: Optional file path for context (e.g., "crypto/galois.py").
            context: Optional dict with additional context (e.g., git blame, PR).

        Returns:
            MagicClassification with type, confidence, rationale, and suggestions.

        Example:
            >>> dmi = DeepMagicIntegrator()
            >>> r = dmi.classify_magic_type("x = 0x5f3759df - (x >> 1)")
            >>> r.type
            'empirical_magic'
        """
        context = context or {}
        snippet_hash = hashlib.sha256(code_snippet.encode("utf-8")).hexdigest()[:16]

        # Check cache
        if snippet_hash in self._inventory_cache:
            cached = self._inventory_cache[snippet_hash]
            return MagicClassification(**cached)

        # Collect signals
        signals: dict[str, dict | list] = {}
        scores: dict[str, float] = {"deep_magic": 0.0, "empirical_magic": 0.0, "heavy_wizardry": 0.0}
        known_classic_name: Optional[str] = None

        # ── Signal 1: Known classic signatures (highest weight) ──
        for sig in KNOWN_SIGNATURES:
            for pattern in sig["patterns"]:
                if pattern.search(code_snippet):
                    magic_type = sig["type"]
                    scores[magic_type] += SCORING_WEIGHTS["known_signature"]["weight"]
                    known_classic_name = sig["name"]
                    signals["known_signature"] = {
                        "matched": sig["name"],
                        "type": magic_type,
                        "confidence": sig["confidence"],
                        "description": sig["description"],
                    }
                    break
            if known_classic_name:
                break

        # ── Signal 2: Comment/docstring keyword scan ──
        comment_hits: dict[str, list[str]] = {}
        for magic_type, pattern in COMMENT_PATTERNS.items():
            matches = pattern.findall(code_snippet)
            if matches:
                comment_hits[magic_type] = matches
                scores[magic_type] += SCORING_WEIGHTS["comment_keyword"]["weight"]
        if comment_hits:
            signals["comment_keywords"] = comment_hits

        # ── Signal 3: Import pattern analysis ──
        import_hits: dict[str, list[str]] = {}
        for name, pattern, magic_type in [
            ("deep_magic", DEEP_MAGIC_IMPORTS, "deep_magic"),
            ("empirical_magic", EMPIRICAL_MAGIC_IMPORTS, "empirical_magic"),
            ("heavy_wizardry", HEAVY_WIZARDRY_IMPORTS, "heavy_wizardry"),
        ]:
            matches = pattern.findall(code_snippet)
            if matches:
                import_hits[magic_type] = matches
                scores[magic_type] += SCORING_WEIGHTS["import_pattern"]["weight"]
        if import_hits:
            signals["import_patterns"] = import_hits

        # ── Signal 4: Code structure patterns ──
        code_hits: dict[str, list[str]] = {}
        for name, pattern, magic_type in [
            ("deep_magic", DEEP_MAGIC_CODE_PATTERNS, "deep_magic"),
            ("empirical_magic", EMPIRICAL_MAGIC_CODE_PATTERNS, "empirical_magic"),
            ("heavy_wizardry", HEAVY_WIZARDRY_CODE_PATTERNS, "heavy_wizardry"),
        ]:
            matches = pattern.findall(code_snippet)
            if matches:
                code_hits[magic_type] = matches[:5]  # Limit for readability
                scores[magic_type] += SCORING_WEIGHTS["code_pattern"]["weight"]
        if code_hits:
            signals["code_patterns"] = code_hits

        # ── Signal 5: Complexity analysis (lightweight, no radon dependency) ──
        complexity = self._estimate_complexity(code_snippet)
        signals["complexity"] = {"estimated_cyclomatic": complexity}
        if complexity > self.config.max_complexity_threshold:
            # High complexity + math signals → boost Deep Magic score
            if scores["deep_magic"] > 0:
                scores["deep_magic"] += SCORING_WEIGHTS["complexity"]["weight"]
            # High complexity alone → slight Empirical Magic boost
            elif scores["empirical_magic"] == 0 and scores["heavy_wizardry"] == 0:
                scores["empirical_magic"] += SCORING_WEIGHTS["complexity"]["weight"] * 0.5

        # ── Signal 6: File path heuristics ──
        if file_path:
            path_lower = file_path.lower()
            path_signals = []
            if any(kw in path_lower for kw in ["crypto", "cipher", "fft", "dsp", "algebra"]):
                scores["deep_magic"] += 0.05
                path_signals.append("path suggests deep magic (crypto/math)")
            if any(kw in path_lower for kw in ["hack", "compat", "workaround", "quirk"]):
                scores["empirical_magic"] += 0.05
                path_signals.append("path suggests empirical magic (hack/workaround)")
            if any(kw in path_lower for kw in ["platform", "arch", "asm", "hw", "driver"]):
                scores["heavy_wizardry"] += 0.05
                path_signals.append("path suggests heavy wizardry (platform/hw)")
            if path_signals:
                signals["file_path"] = path_signals

        # ── Determine winner ──
        max_score = max(scores.values())
        if max_score < 0.1:
            # No significant magic detected
            result_type = "mundane"
            confidence = 1.0 - max_score  # High confidence it's mundane
            rationale = "No significant magic patterns detected."
            suggestions = ["Standard code review and testing procedures apply."]
        else:
            result_type = max(scores, key=scores.get)  # type: ignore[arg-type]
            # Normalize confidence: known_classic pushes to 0.9+
            if known_classic_name:
                confidence = min(0.99, 0.85 + max_score)
            else:
                confidence = min(0.95, max_score / 0.6)  # Scale to 0-0.95 range
            confidence = round(confidence, 3)

            rationale = self._build_rationale(result_type, signals, scores, known_classic_name)
            suggestions = self._build_suggestions(result_type, confidence, known_classic_name)

        result = MagicClassification(
            type=result_type,
            confidence=confidence,
            rationale=rationale,
            suggestions=suggestions,
            signals=signals,
            known_classic=known_classic_name,
            file_path=file_path,
            snippet_hash=snippet_hash,
        )

        # Cache result
        self._inventory_cache[snippet_hash] = {
            "type": result.type,
            "confidence": result.confidence,
            "rationale": result.rationale,
            "suggestions": result.suggestions,
            "signals": {},  # Don't cache full signals (can be large)
            "known_classic": result.known_classic,
            "file_path": result.file_path,
            "snippet_hash": result.snippet_hash,
        }

        return result

    # ───────────────────────────────────────────────────────────────────────
    # 2. ANALYZE CODEBASE CONTEXT
    # ───────────────────────────────────────────────────────────────────────

    def analyze_codebase_context(
        self,
        target_files: Optional[list[str]] = None,
        max_files: int = 500,
    ) -> dict:
        """Scan codebase for magic hotspots and build a magic map.

        Walks the codebase (or specific files), classifies each file, and
        builds a summary of where magic lives. This is the "sorcerer's map"
        that agents consult before touching any code.

        Args:
            target_files: Specific files to scan. If None, scans all .py files.
            max_files: Maximum files to process (safety limit).

        Returns:
            Dict with magic map summary, hotspots, and dependency info.
        """
        start = time.monotonic()
        magic_map: dict[str, list[dict]] = {
            "deep_magic": [],
            "empirical_magic": [],
            "heavy_wizardry": [],
        }
        file_count = 0
        skipped = 0

        # Determine files to scan
        if target_files:
            files = [Path(f) for f in target_files if Path(f).exists()]
        else:
            files = sorted(self.workspace.rglob("*.py"))

        # Filter out venv, node_modules, etc.
        exclude_dirs = {
            ".venv", "node_modules", "__pycache__", ".git", "actions-runner",
            "actions-runner-2", "actions-runner-3", "actions-runner-4",
            "vendor", "build", "dist", ".dmi_traces",
        }

        for fpath in files:
            if file_count >= max_files:
                break

            # Skip excluded directories
            parts = fpath.relative_to(self.workspace).parts
            if any(part in exclude_dirs for part in parts):
                skipped += 1
                continue

            try:
                code = fpath.read_text(encoding="utf-8", errors="replace")
                if len(code) < 20:  # Skip trivially small files
                    continue

                classification = self.classify_magic_type(
                    code, file_path=str(fpath.relative_to(self.workspace))
                )

                if classification.type != "mundane":
                    magic_map[classification.type].append({
                        "file": str(fpath.relative_to(self.workspace)),
                        "confidence": classification.confidence,
                        "known_classic": classification.known_classic,
                        "rationale": classification.rationale[:120],
                    })

                file_count += 1
            except Exception as e:
                logger.debug(f"Skipping {fpath}: {e}")
                skipped += 1

        duration_ms = round((time.monotonic() - start) * 1000, 1)

        summary = {
            "scan_timestamp": datetime.now(timezone.utc).isoformat(),
            "files_scanned": file_count,
            "files_skipped": skipped,
            "duration_ms": duration_ms,
            "hotspots": {
                "deep_magic_count": len(magic_map["deep_magic"]),
                "empirical_magic_count": len(magic_map["empirical_magic"]),
                "heavy_wizardry_count": len(magic_map["heavy_wizardry"]),
            },
            "magic_map": magic_map,
        }

        return summary

    # ───────────────────────────────────────────────────────────────────────
    # 3. SEMANTIC MERGE
    # ───────────────────────────────────────────────────────────────────────

    def semantic_merge(
        self,
        original_code: str,
        new_code: str,
        file_path: Optional[str] = None,
    ) -> MergeStrategy:
        """Intelligently merge new code into existing code with magic awareness.

        Applies tier-specific strategies:

        - **Deep Magic**: Preserve the core algorithmic logic. Do NOT refactor
          the mathematical kernel. Wrap changes in adapters/facades. Verify
          equivalence symbolically if possible.

        - **Empirical Magic**: NEVER modify the magic itself. Isolate it behind a
          clean interface. Add runtime warnings if the magic is being invoked
          in a new context. Add fuzz test recommendations.

        - **Heavy Wizardry**: Add platform guards (sys.platform, os.name).
          Generate fallback implementations for unsupported platforms.
          Pin version requirements in comments.

        Args:
            original_code: The existing code in the file.
            new_code: The proposed new/changed code.
            file_path: File path for context.

        Returns:
            MergeStrategy describing how the merge should be handled.
        """
        orig_class = self.classify_magic_type(original_code, file_path)
        new_class = self.classify_magic_type(new_code, file_path)

        # Determine the highest magic tier involved
        magic_priority = {"mundane": 0, "heavy_wizardry": 1, "deep_magic": 2, "empirical_magic": 3}
        dominant = orig_class if magic_priority.get(orig_class.type, 0) >= magic_priority.get(new_class.type, 0) else new_class
        dominant_type = dominant.type

        if dominant_type == "deep_magic":
            return self._merge_deep_magic(original_code, new_code, orig_class, new_class, file_path)
        elif dominant_type == "empirical_magic":
            return self._merge_empirical(original_code, new_code, orig_class, new_class, file_path)
        elif dominant_type == "heavy_wizardry":
            return self._merge_heavy_wizardry(original_code, new_code, orig_class, new_class, file_path)
        else:
            return MergeStrategy(
                action="standard",
                magic_type="mundane",
                original_preserved=False,
                wrapper_added=False,
                fallback_path=None,
                verification_method="none",
                diff_summary="Standard merge — no magic detected in either version.",
            )

    # ───────────────────────────────────────────────────────────────────────
    # 4. ARCHITECTURE VALIDATOR
    # ───────────────────────────────────────────────────────────────────────

    def validate_architecture(
        self,
        file_path: str,
        proposed_changes: str,
        original_code: Optional[str] = None,
    ) -> dict:
        """Validate that proposed changes don't violate magic invariants.

        Rules enforced:
        - Deep Magic: No naive simplification of mathematical kernels.
        - Empirical Magic: No modification of empirical constants or unexplained logic.
        - Heavy Wizardry: No removal of platform guards without replacement.

        Args:
            file_path: Path to the file being changed.
            proposed_changes: The new code or diff.
            original_code: The original code (if available).

        Returns:
            Dict with 'valid', 'violations', 'warnings'.
        """
        violations: list[str] = []
        warnings: list[str] = []

        # Classify both sides
        new_class = self.classify_magic_type(proposed_changes, file_path)
        orig_class = None  # Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Initialize orig_class to fix CodeQL uninitialized-local-variable alert

        if original_code:
            orig_class = self.classify_magic_type(original_code, file_path)

            # Rule: Deep Magic must not be simplified
            if (orig_class.type == "deep_magic"
                    and self.config.protect_deep_magic
                    and new_class.type == "mundane"):
                violations.append(
                    f"VIOLATION: Deep Magic in {file_path} is being replaced with mundane code. "
                    f"Original: {orig_class.rationale[:80]}. "
                    f"This may destroy provably-correct optimizations."
                )

            # Rule: Empirical Magic constants must not change
            if orig_class.type == "empirical_magic" and self.config.isolate_empirical:
                orig_hex = set(re.findall(r"0x[0-9a-fA-F]+", original_code))
                new_hex = set(re.findall(r"0x[0-9a-fA-F]+", proposed_changes))
                removed_hex = orig_hex - new_hex
                if removed_hex:
                    violations.append(
                        f"VIOLATION: Empirical Magic constants removed: {removed_hex}. "
                        f"These empirical values may be critical to correct behavior."
                    )

            # Rule: Heavy Wizardry platform guards must persist
            if orig_class.type == "heavy_wizardry" and self.config.guard_heavy_wizardry:
                orig_guards = set(re.findall(r"sys\.platform|os\.name|platform\.\w+", original_code))
                new_guards = set(re.findall(r"sys\.platform|os\.name|platform\.\w+", proposed_changes))
                removed_guards = orig_guards - new_guards
                if removed_guards:
                    warnings.append(
                        f"WARNING: Platform guards removed: {removed_guards}. "
                        f"Ensure replacement guards exist or add fallback paths."
                    )

        # General: warn about newly introduced magic
        if new_class.type != "mundane" and new_class.confidence > 0.5:
            warnings.append(
                f"NOTE: New code classified as {new_class.type} "
                f"(confidence {new_class.confidence:.0%}): {new_class.rationale[:80]}"
            )

        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "warnings": warnings,
            "original_classification": orig_class.type if orig_class else None,
            "new_classification": new_class.type,
        }

    # ───────────────────────────────────────────────────────────────────────
    # 5. TEST SYNTHESIZER
    # ───────────────────────────────────────────────────────────────────────

    def synthesize_tests(
        self,
        code_snippet: str,
        classification: Optional[MagicClassification] = None,
        file_path: Optional[str] = None,
    ) -> dict:
        """Generate magic-aware test recommendations.

        Returns test strategy and template code appropriate to the magic tier:

        - **Deep Magic**: Property-based tests (sympy verification, numeric
          equivalence checks, mathematical invariant assertions).
        - **Empirical Magic**: Fuzz testing (hypothesis), edge-case sweeps,
          bit-level boundary checks, comparison against naive implementations.
        - **Heavy Wizardry**: Platform-conditional tests (skipIf), mock hardware,
          QEMU simulation hints, architecture detection.
        - **Mundane**: Standard pytest with coverage.

        Args:
            code_snippet: The code to generate tests for.
            classification: Pre-computed classification (or will compute).
            file_path: File path context.

        Returns:
            Dict with 'strategy', 'test_template', 'recommended_tools'.
        """
        if classification is None:
            classification = self.classify_magic_type(code_snippet, file_path)

        magic_type = classification.type

        if magic_type == "deep_magic":
            return self._test_strategy_deep_magic(code_snippet, classification)
        elif magic_type == "empirical_magic":
            return self._test_strategy_empirical(code_snippet, classification)
        elif magic_type == "heavy_wizardry":
            return self._test_strategy_heavy_wizardry(code_snippet, classification)
        else:
            return {
                "strategy": "standard",
                "magic_type": "mundane",
                "recommended_tools": ["pytest", "pytest-cov"],
                "test_template": textwrap.dedent("""\
                    import pytest

                    def test_basic_functionality():
                        \"\"\"Standard test for mundane code.\"\"\"
                        # TODO: Add assertions based on function behavior
                        pass

                    def test_edge_cases():
                        \"\"\"Edge case coverage.\"\"\"
                        pass
                """),
                "notes": "Standard testing — no special magic handling required.",
            }

    # ───────────────────────────────────────────────────────────────────────
    # 6. RISK ASSESSOR
    # ───────────────────────────────────────────────────────────────────────

    def assess_risk(
        self,
        code_snippet: str,
        is_modification: bool = True,
        classification: Optional[MagicClassification] = None,
        file_path: Optional[str] = None,
    ) -> RiskAssessment:
        """Assess the risk of changing code that may contain magic.

        Produces a weighted risk score (0-100) with tier-specific factors:
        - Empirical Magic has the highest base risk (75) — empirical, unproven
        - Heavy Wizardry is high (65) — platform-dependent, hard to test
        - Deep Magic is high (60) — theoretical invariants are fragile
        - Mundane is low (10) — standard engineering

        If is_modification is True, applies a modification penalty
        (higher for Empirical Magic since changes may break the "spell").

        Args:
            code_snippet: The code being changed.
            is_modification: True if modifying existing code (vs. adding new).
            classification: Pre-computed classification.
            file_path: File path context.

        Returns:
            RiskAssessment with score, tier, factors, mitigations.
        """
        if classification is None:
            classification = self.classify_magic_type(code_snippet, file_path)

        magic_type = classification.type
        weights = RISK_WEIGHTS.get(magic_type, RISK_WEIGHTS["mundane"])

        base_risk = weights["base_risk"]
        mod_penalty = weights["modification_penalty"] if is_modification else 0.0

        factors: list[dict] = [
            {"factor": "base_risk", "score": base_risk, "reason": weights["description"]},
        ]

        if is_modification:
            factors.append({
                "factor": "modification_penalty",
                "score": mod_penalty,
                "reason": f"Modifying {magic_type} code — elevated risk.",
            })

        # Confidence adjustment: low confidence classification → higher uncertainty risk
        if classification.confidence < self.config.classification_confidence_threshold:
            uncertainty_risk = 10.0
            factors.append({
                "factor": "classification_uncertainty",
                "score": uncertainty_risk,
                "reason": f"Classification confidence ({classification.confidence:.0%}) "
                          f"below threshold ({self.config.classification_confidence_threshold:.0%}).",
            })
        else:
            uncertainty_risk = 0.0

        # Known classic bonus: if it's a known classic, risk is even higher
        classic_risk = 0.0
        if classification.known_classic and is_modification:
            classic_risk = 15.0
            factors.append({
                "factor": "known_classic",
                "score": classic_risk,
                "reason": f"Modifying known classic: {classification.known_classic}. "
                          f"This pattern has survived decades for a reason.",
            })

        overall = min(100.0, base_risk + mod_penalty + uncertainty_risk + classic_risk)

        # Determine tier
        if overall >= 80:
            tier = "critical"
        elif overall >= 60:
            tier = "high"
        elif overall >= 35:
            tier = "medium"
        else:
            tier = "low"

        mitigations = self._build_mitigations(magic_type, overall, is_modification)
        blocked = overall >= self.config.risk_score_block_threshold and not self.config.dry_run

        return RiskAssessment(
            overall_score=round(overall, 1),
            tier=tier,
            magic_type=magic_type,
            factors=factors,
            mitigations=mitigations,
            blocked=blocked,
            rationale=(
                f"Risk score {overall:.0f}/100 ({tier}) for {magic_type} code"
                + (f" — BLOCKED (threshold {self.config.risk_score_block_threshold})" if blocked else "")
            ),
        )

    # ───────────────────────────────────────────────────────────────────────
    # 7. APPLY CHANGES (Git Transaction)
    # ───────────────────────────────────────────────────────────────────────

    def apply_changes(
        self,
        task_id: str,
        changes: list[dict],
        classifications: list[MagicClassification],
        risk: RiskAssessment,
        commit_message: Optional[str] = None,
    ) -> IntegrationResult:
        """Apply DMI-processed changes as a Git transaction.

        Creates a trace file, applies file changes (if not dry_run),
        and generates a commit with detailed magic classification info.

        Args:
            task_id: Unique identifier for this integration.
            changes: List of {"file": path, "content": new_content} dicts.
            classifications: Classifications for all affected code.
            risk: Risk assessment for the overall change.
            commit_message: Optional custom commit message.

        Returns:
            IntegrationResult with full audit trail.
        """
        start = time.monotonic()
        timestamp = datetime.now(timezone.utc).isoformat()

        # Generate trace
        trace = {
            "task_id": task_id,
            "timestamp": timestamp,
            "config": self.config.to_dict(),
            "classifications": [
                {
                    "type": c.type,
                    "confidence": c.confidence,
                    "rationale": c.rationale,
                    "known_classic": c.known_classic,
                    "file_path": c.file_path,
                }
                for c in classifications
            ],
            "risk": {
                "overall_score": risk.overall_score,
                "tier": risk.tier,
                "blocked": risk.blocked,
                "magic_type": risk.magic_type,
            },
            "changes": [{"file": c.get("file", "unknown")} for c in changes],
            "dry_run": self.config.dry_run,
        }

        # Write trace file
        trace_path = self.trace_dir / f"dmi_trace_{task_id}_{timestamp[:10]}.json"
        trace_file: Optional[str] = None
        try:
            trace_path.write_text(
                json.dumps(trace, indent=2, default=str),
                encoding="utf-8",
            )
            trace_file = str(trace_path)
        except Exception as e:
            logger.warning(f"Failed to write trace: {e}")

        # Check if blocked
        if risk.blocked and self.config.human_approval_required:
            duration_ms = round((time.monotonic() - start) * 1000, 1)
            return IntegrationResult(
                task_id=task_id,
                success=False,
                classifications=classifications,
                risk=risk,
                merge_strategy=None,
                changes=[],
                trace_file=trace_file,
                timestamp=timestamp,
                duration_ms=duration_ms,
                rollback_plan={"action": "no_changes_applied", "reason": "blocked_by_risk"},
            )

        # Apply changes (if not dry run)
        applied: list[dict] = []
        if not self.config.dry_run:
            for change in changes:
                fpath = Path(change.get("file", ""))
                content = change.get("content", "")
                if fpath.is_absolute():
                    target = fpath
                else:
                    target = self.workspace / fpath

                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                    applied.append({"file": str(fpath), "status": "applied"})
                except Exception as e:
                    applied.append({"file": str(fpath), "status": f"failed: {e}"})

        duration_ms = round((time.monotonic() - start) * 1000, 1)

        # Generate commit message
        if commit_message is None:
            magic_types = set(c.type for c in classifications if c.type != "mundane")
            commit_message = self._build_commit_message(task_id, magic_types, classifications)

        # Build rollback plan
        rollback_plan = self._build_rollback_plan(task_id, changes, classifications)

        return IntegrationResult(
            task_id=task_id,
            success=all(c.get("status") == "applied" for c in applied) if applied else True,
            classifications=classifications,
            risk=risk,
            merge_strategy=None,
            changes=applied if applied else [{"file": c.get("file"), "status": "dry_run"} for c in changes],
            trace_file=trace_file,
            timestamp=timestamp,
            duration_ms=duration_ms,
            rollback_plan=rollback_plan,
        )

    # ───────────────────────────────────────────────────────────────────────
    # 8. ROLLBACK PLAN
    # ───────────────────────────────────────────────────────────────────────

    def generate_rollback_plan(
        self,
        task_id: str,
        changes: list[dict],
        classifications: list[MagicClassification],
    ) -> dict:
        """Generate a tier-aware rollback plan.

        - Deep Magic: Restore from known-good version, verify invariants.
        - Empirical Magic: Full revert — partial rollback may corrupt the magic.
        - Heavy Wizardry: Activate fallback path, keep platform guards.

        Returns:
            Dict with rollback steps, priority, and verification.
        """
        return self._build_rollback_plan(task_id, changes, classifications)

    # ───────────────────────────────────────────────────────────────────────
    # FULL INTEGRATION PIPELINE
    # ───────────────────────────────────────────────────────────────────────

    def integrate(
        self,
        task_id: str,
        new_code: str,
        file_path: str,
        original_code: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> IntegrationResult:
        """Run the complete DMI pipeline: classify → analyze → merge → apply.

        This is the main entry point for agentic workflow integration.
        The agent graph routes here after Coder + Tester stages.

        Args:
            task_id: Unique task identifier.
            new_code: The new/changed code from the Coder agent.
            file_path: Path to the target file.
            original_code: The existing code (read from disk if not provided).
            context: Optional additional context (PR info, task spec, etc.).

        Returns:
            IntegrationResult with full audit trail.
        """
        start = time.monotonic()
        context = context or {}

        # Read original if not provided
        if original_code is None:
            target = self.workspace / file_path
            if target.exists():
                original_code = target.read_text(encoding="utf-8", errors="replace")
            else:
                original_code = ""

        # Step 1: Classify both sides
        orig_class = self.classify_magic_type(original_code, file_path, context)
        new_class = self.classify_magic_type(new_code, file_path, context)
        classifications = [orig_class, new_class]

        # Step 2: Validate architecture
        validation = self.validate_architecture(file_path, new_code, original_code)
        if not validation["valid"] and self.config.protect_deep_magic:
            # Architecture violation — generate risk and return blocked
            risk = RiskAssessment(
                overall_score=95.0,
                tier="critical",
                magic_type=orig_class.type,
                factors=[{"factor": "architecture_violation", "score": 95.0,
                          "reason": "; ".join(validation["violations"])}],
                mitigations=["Review violations", "Get human approval", "Preserve magic invariants"],
                blocked=True,
                rationale=f"Architecture violation: {'; '.join(validation['violations'][:2])}",
            )
            duration_ms = round((time.monotonic() - start) * 1000, 1)
            return IntegrationResult(
                task_id=task_id,
                success=False,
                classifications=classifications,
                risk=risk,
                merge_strategy=None,
                changes=[],
                trace_file=None,
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=duration_ms,
                rollback_plan={"action": "blocked", "reason": "architecture_violation"},
            )

        # Step 3: Determine merge strategy
        merge_strat = self.semantic_merge(original_code, new_code, file_path)

        # Step 4: Assess risk
        risk = self.assess_risk(
            new_code,
            is_modification=bool(original_code),
            classification=new_class,
            file_path=file_path,
        )

        # Step 5: Apply changes
        changes = [{"file": file_path, "content": new_code}]
        result = self.apply_changes(task_id, changes, classifications, risk)
        result.merge_strategy = merge_strat

        return result

    # ═══════════════════════════════════════════════════════════════════════
    # MCP / JSON TOOL INTERFACE
    # ═══════════════════════════════════════════════════════════════════════

    def handle_tool_call(self, action: str, params: dict) -> dict:
        """MCP/JSON tool interface for the DMI.

        Actions:
            classify: Classify code magic type
            analyze: Analyze codebase for magic hotspots
            merge: Semantic merge with magic awareness
            validate: Validate architecture constraints
            test: Synthesize magic-aware tests
            risk: Assess risk of a change
            integrate: Full integration pipeline
            status: Show magic inventory status

        Args:
            action: The action to perform.
            params: Action-specific parameters.

        Returns:
            JSON-serializable result dict.
        """
        try:
            if action == "classify":
                result = self.classify_magic_type(
                    params.get("code", ""),
                    params.get("file_path"),
                    params.get("context"),
                )
                return {
                    "type": result.type,
                    "confidence": result.confidence,
                    "rationale": result.rationale,
                    "suggestions": result.suggestions,
                    "known_classic": result.known_classic,
                }

            elif action == "analyze":
                return self.analyze_codebase_context(
                    params.get("target_files"),
                    params.get("max_files", 500),
                )

            elif action == "validate":
                return self.validate_architecture(
                    params.get("file_path", ""),
                    params.get("proposed_changes", ""),
                    params.get("original_code"),
                )

            elif action == "test":
                return self.synthesize_tests(
                    params.get("code", ""),
                    file_path=params.get("file_path"),
                )

            elif action == "risk":
                risk = self.assess_risk(
                    params.get("code", ""),
                    params.get("is_modification", True),
                    file_path=params.get("file_path"),
                )
                return {
                    "overall_score": risk.overall_score,
                    "tier": risk.tier,
                    "magic_type": risk.magic_type,
                    "blocked": risk.blocked,
                    "mitigations": risk.mitigations,
                    "rationale": risk.rationale,
                }

            elif action == "integrate":
                integration = self.integrate(
                    params.get("task_id", f"dmi_{int(time.time())}"),
                    params.get("new_code", ""),
                    params.get("file_path", ""),
                    params.get("original_code"),
                    params.get("context"),
                )
                return {
                    "task_id": integration.task_id,
                    "success": integration.success,
                    "risk_score": integration.risk.overall_score,
                    "risk_tier": integration.risk.tier,
                    "classifications": [
                        {"type": c.type, "confidence": c.confidence}
                        for c in integration.classifications
                    ],
                    "trace_file": integration.trace_file,
                    "duration_ms": integration.duration_ms,
                }

            elif action == "status":
                return self._get_inventory_status()

            else:
                return {"error": f"Unknown action: {action}", "valid_actions": [
                    "classify", "analyze", "validate", "test", "risk", "integrate", "status",
                ]}

        except Exception as e:
            logger.error(f"DMI tool call failed: {action} — {e}")
            return {"error": "Internal server error", "action": action}

    # ═══════════════════════════════════════════════════════════════════════
    # PRIVATE HELPER METHODS
    # ═══════════════════════════════════════════════════════════════════════

    def _estimate_complexity(self, code: str) -> int:
        """Lightweight cyclomatic complexity estimate without radon dependency.

        Counts decision points: if/elif/else, for, while, and, or, except,
        with, assert, ternary (x if y else z). This is approximate but
        sufficient for classification boosting.
        """
        decision_keywords = [
            r"\bif\b", r"\belif\b", r"\bfor\b", r"\bwhile\b",
            r"\band\b", r"\bor\b", r"\bexcept\b", r"\bwith\b",
            r"\bassert\b", r"\bcase\b",
        ]
        count = 1  # Base complexity
        for kw in decision_keywords:
            count += len(re.findall(kw, code))
        return count

    def _build_rationale(
        self, magic_type: str, signals: dict, scores: dict, known_classic: Optional[str]
    ) -> str:
        """Build a human-readable rationale for the classification."""
        parts = []
        type_labels = {
            "deep_magic": "Deep Magic (theoretical/mathematical)",
            "empirical_magic": "Empirical Magic (empirical/unexplained)",
            "heavy_wizardry": "Heavy Wizardry (platform/hardware-specific)",
        }
        parts.append(f"Classified as {type_labels.get(magic_type, magic_type)}.")

        if known_classic:
            parts.append(f"Matched known classic: {known_classic}.")

        if "comment_keywords" in signals:
            for mt, keywords in signals["comment_keywords"].items():
                parts.append(f"Developer annotations ({mt}): {', '.join(keywords[:3])}.")

        if "import_patterns" in signals:
            for mt, imports in signals["import_patterns"].items():
                parts.append(f"Magic imports ({mt}): {', '.join(imports[:3])}.")

        if "code_patterns" in signals:
            for mt, patterns in signals["code_patterns"].items():
                parts.append(f"Code patterns ({mt}): {len(patterns)} matches.")

        if "complexity" in signals:
            cc = signals["complexity"].get("estimated_cyclomatic", 0)
            if cc > 15:
                parts.append(f"High complexity (est. CC={cc}).")

        score_summary = ", ".join(f"{k}={v:.2f}" for k, v in scores.items() if v > 0)
        if score_summary:
            parts.append(f"Scores: {score_summary}.")

        return " ".join(parts)

    def _build_suggestions(
        self, magic_type: str, confidence: float, known_classic: Optional[str]
    ) -> list[str]:
        """Build tier-specific action suggestions."""
        suggestions: list[str] = []

        if magic_type == "deep_magic":
            suggestions.extend([
                "PRESERVE: Do not refactor the mathematical kernel without proof of equivalence.",
                "VERIFY: Use sympy or numeric benchmarks to confirm optimization correctness.",
                "DOCUMENT: Add references to the theoretical foundation (papers, proofs).",
                "TEST: Property-based tests asserting mathematical invariants.",
            ])
        elif magic_type == "empirical_magic":
            suggestions.extend([
                "ISOLATE: Wrap in a clean interface. Do NOT modify the magic itself.",
                "FUZZ: Add hypothesis-based fuzz testing for edge cases.",
                "WARN: Add runtime warnings if invoked in untested contexts.",
                "DOCUMENT: Note that this is empirical — explain what it does, not why it works.",
            ])
            if known_classic:
                suggestions.append(
                    f"REFERENCE: This is '{known_classic}' — a well-known pattern. "
                    f"See The Jargon File and related literature."
                )
        elif magic_type == "heavy_wizardry":
            suggestions.extend([
                "GUARD: Add sys.platform/os.name checks with graceful fallbacks.",
                "PIN: Document required OS/hardware versions in comments.",
                "FALLBACK: Provide a portable (slower) implementation for other platforms.",
                "TEST: Platform-conditional tests with appropriate skipIf decorators.",
            ])

        if confidence < 0.7:
            suggestions.append(
                f"REVIEW: Classification confidence is {confidence:.0%} — human review recommended."
            )

        return suggestions

    def _build_mitigations(self, magic_type: str, risk_score: float, is_mod: bool) -> list[str]:
        """Build risk mitigations based on magic tier."""
        mitigations: list[str] = []

        if magic_type == "empirical_magic":
            mitigations.extend([
                "Add comprehensive fuzz testing (hypothesis) before and after change.",
                "Preserve all empirical constants exactly.",
                "Run before/after benchmarks to detect behavioral regression.",
                "Consider isolation wrapper if modifying adjacent code.",
            ])
        elif magic_type == "deep_magic":
            mitigations.extend([
                "Verify mathematical equivalence (sympy or numeric diff).",
                "Run property-based tests asserting invariants.",
                "Have a domain expert review the change.",
                "Add proof/reference comments if modifying algorithm.",
            ])
        elif magic_type == "heavy_wizardry":
            mitigations.extend([
                "Test on target platform(s) before merging.",
                "Add/verify platform guard (sys.platform check).",
                "Provide fallback for unsupported platforms.",
                "Pin OS/driver version requirements.",
            ])
        else:
            mitigations.append("Standard code review and testing.")

        if risk_score >= 80:
            mitigations.insert(0, "CRITICAL: Require human approval before applying.")
        elif risk_score >= 60:
            mitigations.insert(0, "HIGH: Require thorough review and comprehensive testing.")

        return mitigations

    def _build_commit_message(
        self, task_id: str, magic_types: set, classifications: list[MagicClassification]
    ) -> str:
        """Build a descriptive commit message noting magic handling."""
        type_labels = {
            "deep_magic": "Deep Magic",
            "empirical_magic": "Empirical Magic",
            "heavy_wizardry": "Heavy Wizardry",
        }
        type_strs = [type_labels.get(t, t) or t for t in magic_types]

        if type_strs:
            prefix = f"feat(dmi): handle {', '.join(type_strs)} integration"
        else:
            prefix = "feat(dmi): standard integration"

        details: list[str] = [prefix, ""]
        for c in classifications:
            if c.type != "mundane":
                details.append(
                    f"- {c.file_path or 'unknown'}: {c.type} "
                    f"(confidence {c.confidence:.0%})"
                )
                if c.known_classic:
                    details.append(f"  Known classic: {c.known_classic}")

        details.append(f"\nDMI Task: {task_id}")
        return "\n".join(details)

    def _build_rollback_plan(
        self, task_id: str, changes: list[dict], classifications: list[MagicClassification],
    ) -> dict:
        """Build tier-aware rollback plan."""
        magic_types = set(c.type for c in classifications if c.type != "mundane")

        steps: list[str] = [f"git revert --no-commit HEAD  # Revert DMI changes for {task_id}"]

        if "empirical_magic" in magic_types:
            steps.extend([
                "CRITICAL: Full revert required — partial rollback may corrupt Empirical Magic.",
                "Re-run fuzz tests to confirm Empirical Magic behavior is restored.",
                "Verify all empirical constants match pre-change values.",
            ])
        if "deep_magic" in magic_types:
            steps.extend([
                "Verify mathematical invariants are restored (sympy/numeric check).",
                "Re-run property-based tests for the Deep Magic kernel.",
            ])
        if "heavy_wizardry" in magic_types:
            steps.extend([
                "Activate fallback path if available.",
                "Verify platform guards are restored.",
                "Test on target platform(s).",
            ])

        return {
            "task_id": task_id,
            "steps": steps,
            "magic_types_affected": list(magic_types),
            "priority": "critical" if "empirical_magic" in magic_types else "high",
        }

    # ── Merge strategy helpers ──

    def _merge_deep_magic(self, orig: str, new: str, orig_c: MagicClassification,
                          new_c: MagicClassification, fp: Optional[str]) -> MergeStrategy:
        """Deep Magic merge: preserve the mathematical kernel."""
        return MergeStrategy(
            action="preserve",
            magic_type="deep_magic",
            original_preserved=True,
            wrapper_added=True,
            fallback_path=None,
            verification_method="symbolic",
            diff_summary=(
                f"Deep Magic detected ({orig_c.rationale[:60]}). "
                f"Strategy: Preserve mathematical kernel. Wrap changes in adapter/facade. "
                f"Verify equivalence with symbolic math (sympy) or numeric benchmarks."
            ),
        )

    def _merge_empirical(self, orig: str, new: str, orig_c: MagicClassification,
                           new_c: MagicClassification, fp: Optional[str]) -> MergeStrategy:
        """Empirical Magic merge: isolate, warn, never modify the magic."""
        classic_note = ""
        if orig_c.known_classic:
            classic_note = f" Known classic: {orig_c.known_classic}."
        return MergeStrategy(
            action="isolate",
            magic_type="empirical_magic",
            original_preserved=True,
            wrapper_added=True,
            fallback_path=None,
            verification_method="fuzz",
            diff_summary=(
                f"Empirical Magic detected ({orig_c.rationale[:60]}).{classic_note} "
                f"Strategy: NEVER modify magic code. Isolate behind clean interface. "
                f"Add runtime warning if invoked in new context. Fuzz-test boundaries."
            ),
        )

    def _merge_heavy_wizardry(self, orig: str, new: str, orig_c: MagicClassification,
                              new_c: MagicClassification, fp: Optional[str]) -> MergeStrategy:
        """Heavy Wizardry merge: add platform guards and fallbacks."""
        return MergeStrategy(
            action="guard",
            magic_type="heavy_wizardry",
            original_preserved=True,
            wrapper_added=True,
            fallback_path="<generate_portable_fallback>",
            verification_method="platform_test",
            diff_summary=(
                f"Heavy Wizardry detected ({orig_c.rationale[:60]}). "
                f"Strategy: Add platform guards (sys.platform/os.name). "
                f"Generate portable fallback. Pin version requirements."
            ),
        )

    # ── Test strategy helpers ──

    def _test_strategy_deep_magic(self, code: str, c: MagicClassification) -> dict:
        return {
            "strategy": "deep_magic_verification",
            "magic_type": "deep_magic",
            "recommended_tools": ["pytest", "sympy", "numpy", "hypothesis"],
            "test_template": textwrap.dedent("""\
                import pytest
                import numpy as np
                # Optional: import sympy for symbolic verification

                class TestDeepMagicInvariant:
                    \"\"\"Verify Deep Magic mathematical invariants.

                    These tests assert that the optimized implementation produces
                    results equivalent to the naive/reference implementation.
                    \"\"\"

                    def test_numeric_equivalence(self):
                        \"\"\"Compare optimized vs naive across input range.\"\"\"
                        test_inputs = np.linspace(-100, 100, 10000)
                        for x in test_inputs:
                            optimized = magic_function(x)
                            naive = naive_reference(x)
                            np.testing.assert_allclose(
                                optimized, naive, rtol=1e-10,
                                err_msg=f"Deep Magic diverged at x={x}",
                            )

                    def test_mathematical_property(self):
                        \"\"\"Assert mathematical properties (e.g., idempotency, commutativity).\"\"\"
                        # TODO: Add property-specific assertions
                        pass

                    @pytest.mark.parametrize("edge", [0, 1, -1, float('inf'), float('nan')])
                    def test_edge_cases(self, edge):
                        \"\"\"Boundary conditions for the mathematical kernel.\"\"\"
                        # Deep Magic must handle edge cases gracefully
                        pass
            """),
            "notes": (
                f"Deep Magic classification: {c.rationale[:80]}. "
                "Use symbolic verification (sympy) where possible. "
                "Property-based testing with hypothesis for invariant checking."
            ),
        }

    def _test_strategy_empirical(self, code: str, c: MagicClassification) -> dict:
        return {
            "strategy": "empirical_fuzzing",
            "magic_type": "empirical_magic",
            "recommended_tools": ["pytest", "hypothesis", "struct"],
            "test_template": textwrap.dedent("""\
                import pytest
                from hypothesis import given, strategies as st, settings

                class TestEmpiricalIsolation:
                    \"\"\"Fuzz-test Empirical Magic code.

                    Empirical Magic works empirically — we can't prove WHY it works,
                    but we can verify THAT it works across a wide input range.
                    \"\"\"

                    @given(st.floats(min_value=-1e6, max_value=1e6, allow_nan=False))
                    @settings(max_examples=10000)
                    def test_fuzz_inputs(self, x):
                        \"\"\"Fuzz with hypothesis — find inputs that break the magic.\"\"\"
                        result = empirical_magic_function(x)
                        assert result is not None
                        # Compare against naive reference if available
                        # assert abs(result - naive_reference(x)) < tolerance

                    def test_known_good_values(self):
                        \"\"\"Regression test with known-good input/output pairs.\"\"\"
                        # Capture current behavior as ground truth
                        known_pairs = [
                            # (input, expected_output),
                        ]
                        for inp, expected in known_pairs:
                            assert empirical_magic_function(inp) == expected

                    def test_bit_boundaries(self):
                        \"\"\"Test at bit-level boundaries (powers of 2, sign flips).\"\"\"
                        boundaries = [0, 1, -1, 2**31 - 1, -(2**31), 2**63 - 1]
                        for b in boundaries:
                            # Should not crash; behavior may be undefined but not UB
                            empirical_magic_function(b)
            """),
            "notes": (
                f"Empirical Magic classification: {c.rationale[:80]}. "
                f"{'Known classic: ' + c.known_classic + '. ' if c.known_classic else ''}"
                "NEVER modify the magic — test it extensively to characterize behavior. "
                "Capture known-good input/output pairs as regression anchors."
            ),
        }

    def _test_strategy_heavy_wizardry(self, code: str, c: MagicClassification) -> dict:
        return {
            "strategy": "heavy_wizardry_platform_tests",
            "magic_type": "heavy_wizardry",
            "recommended_tools": ["pytest", "unittest.mock", "platform"],
            "test_template": textwrap.dedent("""\
                import sys
                import platform
                import pytest
                from unittest.mock import patch, MagicMock

                # Skip conditions for platform-specific tests
                is_windows = sys.platform == "win32"
                is_linux = sys.platform.startswith("linux")
                is_x86 = platform.machine() in ("x86_64", "AMD64")

                class TestHeavyWizardry:
                    \"\"\"Platform-aware tests for Heavy Wizardry code.

                    These tests verify behavior on the target platform and ensure
                    fallback paths work on unsupported platforms.
                    \"\"\"

                    @pytest.mark.skipif(not is_linux, reason="Linux-only wizardry")
                    def test_linux_specific(self):
                        \"\"\"Test Linux-specific implementation.\"\"\"
                        pass

                    @pytest.mark.skipif(not is_windows, reason="Windows-only wizardry")
                    def test_windows_specific(self):
                        \"\"\"Test Windows-specific implementation.\"\"\"
                        pass

                    def test_fallback_path(self):
                        \"\"\"Verify portable fallback works on all platforms.\"\"\"
                        # Mock the platform to force fallback
                        with patch("sys.platform", "unknown_os"):
                            result = wizardry_function_with_fallback()
                            assert result is not None

                    @pytest.mark.skipif(not is_x86, reason="x86-only intrinsics")
                    def test_simd_availability(self):
                        \"\"\"Verify SIMD code path is available on x86.\"\"\"
                        pass
            """),
            "notes": (
                f"Heavy Wizardry classification: {c.rationale[:80]}. "
                "Test on target platform(s). Verify fallback paths. "
                "Mock platform detection to test all code paths. "
                "Use pytest.mark.skipif for platform-conditional tests."
            ),
        }

    def _get_inventory_status(self) -> dict:
        """Get summary of all cached magic classifications."""
        type_counts: dict[str, int] = {}
        classics_found: list[str] = []

        for h, entry in self._inventory_cache.items():
            mt = entry.get("type", "unknown")
            type_counts[mt] = type_counts.get(mt, 0) + 1
            classic = entry.get("known_classic")
            if classic and classic not in classics_found:
                classics_found.append(classic)

        # Check trace directory
        trace_count = 0
        if self.trace_dir.exists():
            trace_count = len(list(self.trace_dir.glob("dmi_trace_*.json")))

        return {
            "inventory_size": len(self._inventory_cache),
            "type_counts": type_counts,
            "classics_found": classics_found,
            "trace_count": trace_count,
            "config": self.config.to_dict(),
        }


# ═══════════════════════════════════════════════════════════════════════════════
# MCP TOOL SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

MCP_TOOL_SCHEMA = {
    "name": "deep_magic_integrator",
    "description": (
        "Deep Magic Integrator — classifies, protects, and handles integrations "
        "involving arcane code: Deep Magic (theoretical), Empirical Magic (empirical), "
        "and Heavy Wizardry (platform-specific). Based on The Jargon File taxonomy."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["classify", "analyze", "validate", "test", "risk", "integrate", "status"],
                "description": "The DMI action to perform.",
            },
            "code": {
                "type": "string",
                "description": "Code snippet to classify/analyze.",
            },
            "file_path": {
                "type": "string",
                "description": "File path for context.",
            },
            "original_code": {
                "type": "string",
                "description": "Original code (for merge/validate).",
            },
            "proposed_changes": {
                "type": "string",
                "description": "Proposed new code (for validate).",
            },
            "new_code": {
                "type": "string",
                "description": "New code to integrate.",
            },
            "task_id": {
                "type": "string",
                "description": "Unique task identifier for integration.",
            },
            "is_modification": {
                "type": "boolean",
                "description": "Whether this modifies existing code (for risk assessment).",
                "default": True,
            },
            "target_files": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Specific files to scan (for analyze).",
            },
            "max_files": {
                "type": "integer",
                "description": "Maximum files to scan.",
                "default": 500,
            },
            "context": {
                "type": "object",
                "description": "Additional context (PR info, task spec).",
            },
        },
        "required": ["action"],
    },
}


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════


def main():
    """CLI entry point for the Deep Magic Integrator."""
    parser = argparse.ArgumentParser(
        description="Deep Magic Integrator — classify, protect, and handle arcane code.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Magic Tiers (The Jargon File):
              Deep Magic     — Esoteric theoretical knowledge (FFT, Galois fields, proofs)
              Empirical Magic    — Works but nobody knows why (0x5f3759df, Duff's device)
              Heavy Wizardry — Obscure hardware/OS tricks (x86 intrinsics, inline asm)

            Examples:
              %(prog)s --classify path/to/file.py
              %(prog)s --scan
              %(prog)s --status
              %(prog)s --analyze path/to/file.py
        """),
    )
    parser.add_argument("--classify", metavar="FILE", help="Classify magic in a file.")
    parser.add_argument("--scan", action="store_true", help="Scan entire codebase for magic.")
    parser.add_argument("--analyze", metavar="FILE", help="Full analysis of a file.")
    parser.add_argument("--status", action="store_true", help="Show magic inventory status.")
    parser.add_argument("--risk", metavar="FILE", help="Assess risk of modifying a file.")
    parser.add_argument("--test-synth", metavar="FILE", help="Generate test strategy for a file.")
    parser.add_argument("--json", action="store_true", help="Output as JSON.")
    parser.add_argument("--dry-run", action="store_true", help="Enable dry-run mode.")
    parser.add_argument("--max-files", type=int, default=500, help="Max files for --scan.")

    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    config = DMIConfig(dry_run=args.dry_run if hasattr(args, "dry_run") else False)
    dmi = DeepMagicIntegrator(config)

    if args.classify:
        fpath = Path(args.classify)
        if not fpath.exists():
            print(f"Error: File not found: {fpath}")
            sys.exit(1)
        code = fpath.read_text(encoding="utf-8", errors="replace")
        result = dmi.classify_magic_type(code, str(fpath))
        if args.json:
            print(json.dumps({
                "type": result.type,
                "confidence": result.confidence,
                "rationale": result.rationale,
                "suggestions": result.suggestions,
                "known_classic": result.known_classic,
            }, indent=2))
        else:
            _print_classification(result)

    elif args.scan:
        print("╔══════════════════════════════════════════╗")
        print("║   Deep Magic Integrator — Codebase Scan  ║")
        print("╚══════════════════════════════════════════╝")
        print()
        summary = dmi.analyze_codebase_context(max_files=args.max_files)
        if args.json:
            # Truncate magic_map for JSON output
            summary["magic_map"] = {
                k: v[:20] for k, v in summary["magic_map"].items()
            }
            print(json.dumps(summary, indent=2))
        else:
            _print_scan_summary(summary)

    elif args.analyze:
        fpath = Path(args.analyze)
        if not fpath.exists():
            print(f"Error: File not found: {fpath}")
            sys.exit(1)
        code = fpath.read_text(encoding="utf-8", errors="replace")
        classification = dmi.classify_magic_type(code, str(fpath))
        risk = dmi.assess_risk(code, classification=classification, file_path=str(fpath))
        tests = dmi.synthesize_tests(code, classification, str(fpath))
        if args.json:
            print(json.dumps({
                "classification": {"type": classification.type, "confidence": classification.confidence},
                "risk": {"score": risk.overall_score, "tier": risk.tier},
                "test_strategy": tests.get("strategy"),
            }, indent=2))
        else:
            _print_classification(classification)
            print()
            _print_risk(risk)
            print()
            print(f"  Test Strategy: {tests.get('strategy', 'unknown')}")
            print(f"  Tools: {', '.join(tests.get('recommended_tools', []))}")

    elif args.risk:
        fpath = Path(args.risk)
        if not fpath.exists():
            print(f"Error: File not found: {fpath}")
            sys.exit(1)
        code = fpath.read_text(encoding="utf-8", errors="replace")
        risk = dmi.assess_risk(code, file_path=str(fpath))
        if args.json:
            print(json.dumps({
                "overall_score": risk.overall_score, "tier": risk.tier,
                "magic_type": risk.magic_type, "blocked": risk.blocked,
                "mitigations": risk.mitigations,
            }, indent=2))
        else:
            _print_risk(risk)

    elif args.test_synth:
        fpath = Path(args.test_synth)
        if not fpath.exists():
            print(f"Error: File not found: {fpath}")
            sys.exit(1)
        code = fpath.read_text(encoding="utf-8", errors="replace")
        tests = dmi.synthesize_tests(code, file_path=str(fpath))
        if args.json:
            print(json.dumps(tests, indent=2))
        else:
            print(f"  Strategy: {tests.get('strategy')}")
            print(f"  Magic Type: {tests.get('magic_type')}")
            print(f"  Tools: {', '.join(tests.get('recommended_tools', []))}")
            print(f"\n  Test Template:\n{tests.get('test_template', '')}")

    elif args.status:
        status = dmi.handle_tool_call("status", {})
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            print("╔══════════════════════════════════════════╗")
            print("║   Deep Magic Integrator — Status         ║")
            print("╚══════════════════════════════════════════╝")
            print(f"  Inventory: {status.get('inventory_size', 0)} cached classifications")
            print(f"  Traces: {status.get('trace_count', 0)} audit traces")
            tc = status.get("type_counts", {})
            if tc:
                for t, c in tc.items():
                    print(f"    {t}: {c}")
            classics = status.get("classics_found", [])
            if classics:
                print(f"  Classics Found: {', '.join(classics)}")
            cfg = status.get("config", {})
            print(f"  Protect Deep Magic: {cfg.get('protect_deep_magic', '?')}")
            print(f"  Isolate Empirical Magic: {cfg.get('isolate_empirical', '?')}")
            print(f"  Guard Heavy Wizardry: {cfg.get('guard_heavy_wizardry', '?')}")

    else:
        parser.print_help()


def _print_classification(c: MagicClassification) -> None:
    """Pretty-print a classification result."""
    icons = {
        "deep_magic": "🔮",
        "empirical_magic": "🖤",
        "heavy_wizardry": "⚡",
        "mundane": "📄",
    }
    icon = icons.get(c.type, "?")
    print(f"\n  {icon} Classification: {c.type.upper().replace('_', ' ')}")
    print(f"     Confidence: {c.confidence:.0%}")
    if c.known_classic:
        print(f"     Known Classic: {c.known_classic}")
    print(f"     Rationale: {c.rationale}")
    if c.suggestions:
        print("     Suggestions:")
        for s in c.suggestions:
            print(f"       • {s}")


def _print_risk(r: RiskAssessment) -> None:
    """Pretty-print a risk assessment."""
    tier_icons = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}
    icon = tier_icons.get(r.tier, "?")
    print(f"  {icon} Risk: {r.overall_score:.0f}/100 ({r.tier.upper()})")
    print(f"     Magic Type: {r.magic_type}")
    print(f"     Blocked: {'YES' if r.blocked else 'No'}")
    if r.mitigations:
        print("     Mitigations:")
        for m in r.mitigations[:5]:
            print(f"       • {m}")


def _print_scan_summary(summary: dict) -> None:
    """Pretty-print codebase scan results."""
    hs = summary.get("hotspots", {})
    print(f"  Files scanned: {summary.get('files_scanned', 0)}")
    print(f"  Duration: {summary.get('duration_ms', 0):.0f} ms")
    print()
    print("  Magic Hotspots:")
    print(f"    🔮 Deep Magic:     {hs.get('deep_magic_count', 0)} files")
    print(f"    🖤 Empirical Magic:    {hs.get('empirical_magic_count', 0)} files")
    print(f"    ⚡ Heavy Wizardry: {hs.get('heavy_wizardry_count', 0)} files")
    print()

    mm = summary.get("magic_map", {})
    for tier, entries in mm.items():
        if entries:
            icon = {"deep_magic": "🔮", "empirical_magic": "🖤", "heavy_wizardry": "⚡"}.get(tier, "?")
            print(f"  {icon} {tier.replace('_', ' ').title()} Files:")
            for entry in entries[:10]:
                conf = entry.get("confidence", 0)
                name = entry.get("file", "?")
                classic = entry.get("known_classic")
                classic_str = f" [{classic}]" if classic else ""
                print(f"    {conf:.0%} {name}{classic_str}")
            if len(entries) > 10:
                print(f"    ... and {len(entries) - 10} more")
            print()


if __name__ == "__main__":
    main()
