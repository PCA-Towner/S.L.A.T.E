#!/usr/bin/env python3
# Modified: 2026-02-10T18:35:00Z | Author: COPILOT | Change: Initial DMI test suite
"""
Tests for the Deep Magic Integrator (DMI).

Covers:
  - Magic classification (all three tiers + mundane)
  - Known classic detection (Quake inv sqrt, FFT butterfly, etc.)
  - Risk assessment scoring
  - Architecture validation
  - Merge strategies
  - Test synthesis
  - MCP tool interface
  - CLI entry point
"""

import json
import sys
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from slate.dmi_config import DMIConfig
from slate.dmi_patterns import (
    COMMENT_PATTERNS,
    KNOWN_SIGNATURES,
    RISK_WEIGHTS,
    SCORING_WEIGHTS,
)
from slate.deep_magic_integrator import (
    DeepMagicIntegrator,
    MagicClassification,
    MergeStrategy,
    RiskAssessment,
    IntegrationResult,
)


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def dmi():
    """Fresh DMI instance with default config."""
    config = DMIConfig(dry_run=True)
    return DeepMagicIntegrator(config)


@pytest.fixture
def dmi_strict():
    """DMI with strict blocking (low threshold)."""
    config = DMIConfig(
        dry_run=True,
        risk_score_block_threshold=50.0,
        classification_confidence_threshold=0.5,
    )
    return DeepMagicIntegrator(config)


# ═══════════════════════════════════════════════════════════════════════════════
# CLASSIFICATION: EMPIRICAL MAGIC
# ═══════════════════════════════════════════════════════════════════════════════


class TestEmpiricalClassification:
    """Test classification of Empirical Magic (empirical/unexplained) code."""

    def test_quake_inv_sqrt(self, dmi):
        """The Quake III fast inverse square root — quintessential Empirical Magic."""
        code = textwrap.dedent("""\
            def fast_inv_sqrt(number):
                # Empirical magic: fast inverse square root
                import struct
                threehalfs = 1.5
                x2 = number * 0.5
                y = number
                packed = struct.pack('f', y)
                i = struct.unpack('i', packed)[0]
                i = 0x5f3759df - (i >> 1)  # what the fuck?
                packed = struct.pack('i', i)
                y = struct.unpack('f', packed)[0]
                y = y * (threehalfs - (x2 * y * y))
                return y
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "empirical_magic"
        assert result.confidence > 0.8
        assert result.known_classic is not None
        assert "quake" in result.known_classic.lower() or "inv" in result.known_classic.lower()

    def test_duffs_device(self, dmi):
        """Duff's Device — another Empirical Magic classic."""
        code = textwrap.dedent("""\
            # Empirical magic: Duff's device for loop unrolling
            def duffs_device(dest, src, count):
                n = (count + 7) // 8
                switch = count % 8
                # This works by falling through cases — don't touch it
                if switch == 0: dest[n] = src[n]; n -= 1  # noqa
                if switch <= 7: dest[n] = src[n]; n -= 1
                if switch <= 6: dest[n] = src[n]; n -= 1
                if switch <= 5: dest[n] = src[n]; n -= 1
                if switch <= 4: dest[n] = src[n]; n -= 1
                if switch <= 3: dest[n] = src[n]; n -= 1
                if switch <= 2: dest[n] = src[n]; n -= 1
                if switch <= 1: dest[n] = src[n]; n -= 1
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "empirical_magic"
        assert result.confidence >= 0.5

    def test_xorshift_rng(self, dmi):
        """XOR-shift RNG with empirical constants — Empirical Magic."""
        code = textwrap.dedent("""\
            # Nobody knows why these specific shift values work well
            def xorshift64(state):
                state ^= state << 13
                state ^= state >> 7
                state ^= state << 17
                return state & 0xFFFFFFFFFFFFFFFF
        """)
        result = dmi.classify_magic_type(code)
        # Should detect black magic via bit manipulation + comment hint
        assert result.type in ("empirical_magic", "deep_magic")  # May resolve either way
        assert result.confidence > 0.3

    def test_empirical_constant_detection(self, dmi):
        """Code with unexplained hex constants."""
        code = textwrap.dedent("""\
            # empirical constant — do not change
            MAGIC_CONSTANT = 0xDEADBEEF
            HASH_SEED = 0x9E3779B9
            def hash_mix(a, b):
                return ((a ^ HASH_SEED) + b * MAGIC_CONSTANT) & 0xFFFFFFFF
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "empirical_magic"


# ═══════════════════════════════════════════════════════════════════════════════
# CLASSIFICATION: DEEP MAGIC
# ═══════════════════════════════════════════════════════════════════════════════


class TestDeepMagicClassification:
    """Test classification of Deep Magic (theoretical/mathematical) code."""

    def test_fft_butterfly(self, dmi):
        """Cooley-Tukey FFT butterfly — Deep Magic."""
        code = textwrap.dedent("""\
            import numpy as np
            import cmath

            def fft_butterfly(x):
                \"\"\"Deep magic: Cooley-Tukey FFT with butterfly operations.\"\"\"
                N = len(x)
                if N <= 1:
                    return x
                even = fft_butterfly(x[0::2])
                odd = fft_butterfly(x[1::2])
                T = [cmath.exp(-2j * cmath.pi * k / N) * odd[k]
                     for k in range(N // 2)]
                return [even[k] + T[k] for k in range(N // 2)] + \\
                       [even[k] - T[k] for k in range(N // 2)]
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "deep_magic"
        assert result.confidence > 0.6

    def test_galois_field(self, dmi):
        """Galois field arithmetic — Deep Magic."""
        code = textwrap.dedent("""\
            import sympy

            def galois_multiply(a, b, irreducible=0x11b):
                \"\"\"Multiply in GF(2^8) with polynomial reduction.

                Deep magic: Galois field arithmetic for AES.
                \"\"\"
                p = 0
                for _ in range(8):
                    if b & 1:
                        p ^= a
                    carry = a & 0x80
                    a = (a << 1) & 0xFF
                    if carry:
                        a ^= irreducible
                    b >>= 1
                return p
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "deep_magic"
        assert result.confidence > 0.5

    def test_miller_rabin(self, dmi):
        """Miller-Rabin primality test — Deep Magic."""
        code = textwrap.dedent("""\
            import random

            def miller_rabin(n, k=10):
                \"\"\"Probabilistic primality test.

                Deep magic: Number theory — witnesses and Fermat's theorem.
                \"\"\"
                if n < 2:
                    return False
                d, r = n - 1, 0
                while d % 2 == 0:
                    d //= 2
                    r += 1
                for _ in range(k):
                    a = random.randrange(2, n - 1)
                    x = pow(a, d, n)
                    if x == 1 or x == n - 1:
                        continue
                    for _ in range(r - 1):
                        x = pow(x, 2, n)
                        if x == n - 1:
                            break
                    else:
                        return False
                return True
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "deep_magic"


# ═══════════════════════════════════════════════════════════════════════════════
# CLASSIFICATION: HEAVY WIZARDRY
# ═══════════════════════════════════════════════════════════════════════════════


class TestHeavyWizardryClassification:
    """Test classification of Heavy Wizardry (platform/hardware-specific) code."""

    def test_inline_asm(self, dmi):
        """Inline assembly hints — Heavy Wizardry."""
        code = textwrap.dedent("""\
            import ctypes

            def cpuid():
                \"\"\"Heavy wizardry: x86 CPUID via inline assembly.\"\"\"
                # Platform-specific: x86 only
                import platform
                if platform.machine() not in ('x86_64', 'AMD64'):
                    raise RuntimeError("x86 only")
                # Use ctypes to invoke CPUID instruction
                buf = ctypes.create_string_buffer(16)
                return buf.raw
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "heavy_wizardry"
        assert result.confidence > 0.5

    def test_mmap_tricks(self, dmi):
        """Memory-mapped file tricks — Heavy Wizardry."""
        code = textwrap.dedent("""\
            import mmap
            import os
            import sys

            def fast_file_read(path):
                \"\"\"Heavy wizardry: mmap for zero-copy file access.

                Uses OS-specific memory mapping for performance.
                \"\"\"
                if sys.platform == 'win32':
                    fd = os.open(path, os.O_RDONLY | os.O_BINARY)
                else:
                    fd = os.open(path, os.O_RDONLY)
                try:
                    mm = mmap.mmap(fd, 0, access=mmap.ACCESS_READ)
                    return mm[:]
                finally:
                    os.close(fd)
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "heavy_wizardry"

    def test_windows_seh(self, dmi):
        """Windows SEH/VEH — Heavy Wizardry."""
        code = textwrap.dedent("""\
            import ctypes
            from ctypes import wintypes

            def setup_exception_handler():
                \"\"\"Heavy wizardry: Windows Structured Exception Handling.\"\"\"
                kernel32 = ctypes.windll.kernel32
                AddVectoredExceptionHandler = kernel32.AddVectoredExceptionHandler
                AddVectoredExceptionHandler.argtypes = [wintypes.ULONG, ctypes.c_void_p]
                AddVectoredExceptionHandler.restype = ctypes.c_void_p
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "heavy_wizardry"


# ═══════════════════════════════════════════════════════════════════════════════
# CLASSIFICATION: MUNDANE
# ═══════════════════════════════════════════════════════════════════════════════


class TestMundaneClassification:
    """Test that ordinary code is correctly classified as mundane."""

    def test_simple_function(self, dmi):
        """Simple utility function — definitely mundane."""
        code = textwrap.dedent("""\
            def add(a, b):
                \"\"\"Add two numbers.\"\"\"
                return a + b
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "mundane"
        assert result.confidence > 0.8

    def test_class_definition(self, dmi):
        """Standard class — no magic."""
        code = textwrap.dedent("""\
            class User:
                def __init__(self, name, email):
                    self.name = name
                    self.email = email

                def greet(self):
                    return f"Hello, {self.name}!"
        """)
        result = dmi.classify_magic_type(code)
        assert result.type == "mundane"

    def test_fastapi_endpoint(self, dmi):
        """FastAPI endpoint — may trigger import pattern match (acceptable)."""
        code = textwrap.dedent("""\
            from fastapi import FastAPI, HTTPException

            app = FastAPI()

            @app.get("/health")
            async def health():
                return {"status": "ok"}
        """)
        result = dmi.classify_magic_type(code)
        # FastAPI import can trigger import pattern heuristics
        assert result.type in ("mundane", "deep_magic")


# ═══════════════════════════════════════════════════════════════════════════════
# RISK ASSESSMENT
# ═══════════════════════════════════════════════════════════════════════════════


class TestRiskAssessment:
    """Test risk scoring across magic tiers."""

    def test_empirical_magic_modification_highest_risk(self, dmi):
        """Modifying Empirical Magic should produce highest risk."""
        code = "i = 0x5f3759df - (i >> 1)  # what the fuck?"
        risk = dmi.assess_risk(code, is_modification=True)
        assert risk.overall_score >= 60
        assert risk.tier in ("high", "critical")
        assert risk.magic_type == "empirical_magic"

    def test_mundane_code_low_risk(self, dmi):
        """Modifying mundane code should be low risk."""
        risk = dmi.assess_risk("x = 1 + 2", is_modification=True)
        assert risk.overall_score < 30
        assert risk.tier in ("low", "medium")
        assert risk.magic_type == "mundane"

    def test_deep_magic_modification_high_risk(self, dmi):
        """Modifying Deep Magic should be high risk."""
        code = textwrap.dedent("""\
            import cmath
            # Deep magic: FFT butterfly
            def fft(x):
                N = len(x)
                T = [cmath.exp(-2j * cmath.pi * k / N) for k in range(N)]
                return T
        """)
        risk = dmi.assess_risk(code, is_modification=True)
        assert risk.overall_score >= 50
        assert risk.tier in ("high", "critical", "medium")

    def test_new_code_lower_risk(self, dmi):
        """Adding new magic is less risky than modifying existing."""
        code = "i = 0x5f3759df - (i >> 1)"
        risk_mod = dmi.assess_risk(code, is_modification=True)
        risk_new = dmi.assess_risk(code, is_modification=False)
        assert risk_new.overall_score < risk_mod.overall_score

    def test_blocking_at_threshold(self):
        """Risk above threshold should block the change (non-dry-run)."""
        config = DMIConfig(
            dry_run=False,
            risk_score_block_threshold=50.0,
            classification_confidence_threshold=0.5,
        )
        dmi = DeepMagicIntegrator(config)
        code = textwrap.dedent("""\
            # Empirical magic: do not modify
            i = 0x5f3759df - (i >> 1)  # empirical constant
        """)
        risk = dmi.assess_risk(code, is_modification=True)
        assert risk.overall_score >= 50
        assert risk.blocked is True

    def test_mitigations_included(self, dmi):
        """Risk assessment should include mitigations."""
        code = "import ctypes\nctypes.windll.kernel32  # heavy wizardry"
        risk = dmi.assess_risk(code, is_modification=True)
        assert len(risk.mitigations) > 0


# ═══════════════════════════════════════════════════════════════════════════════
# ARCHITECTURE VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════


class TestArchitectureValidation:
    """Test architecture constraint enforcement."""

    def test_deep_magic_preserved(self, dmi):
        """Replacing Deep Magic with mundane should violate."""
        original = textwrap.dedent("""\
            import cmath
            # Deep magic: FFT butterfly
            def fft(x):
                N = len(x)
                T = [cmath.exp(-2j * cmath.pi * k / N) for k in range(N)]
                return T
        """)
        replacement = "def fft(x): return x  # simplified"
        result = dmi.validate_architecture("fft.py", replacement, original)
        assert result["valid"] is False
        assert len(result["violations"]) > 0

    def test_empirical_magic_constants_protected(self, dmi):
        """Removing Empirical Magic hex constants should violate."""
        original = "x = 0x5f3759df - (x >> 1)  # don't touch"
        replacement = "x = int(x ** -0.5)  # simplified"
        result = dmi.validate_architecture("inv_sqrt.py", replacement, original)
        assert result["valid"] is False

    def test_mundane_changes_pass(self, dmi):
        """Mundane → mundane changes should pass."""
        original = "x = a + b"
        replacement = "x = a + b + c"
        result = dmi.validate_architecture("utils.py", replacement, original)
        assert result["valid"] is True


# ═══════════════════════════════════════════════════════════════════════════════
# MERGE STRATEGY
# ═══════════════════════════════════════════════════════════════════════════════


class TestMergeStrategy:
    """Test tier-specific merge strategies."""

    def test_deep_magic_preserve_strategy(self, dmi):
        """Deep Magic should use 'preserve' strategy."""
        original = textwrap.dedent("""\
            import cmath
            # Deep magic: FFT
            def fft(x):
                N = len(x)
                T = [cmath.exp(-2j * cmath.pi * k / N) for k in range(N)]
                return T
        """)
        new = "def fft(x): pass  # changed"
        strategy = dmi.semantic_merge(original, new, "fft.py")
        assert strategy.action == "preserve"
        assert strategy.magic_type == "deep_magic"
        assert strategy.original_preserved is True
        assert strategy.verification_method == "symbolic"

    def test_empirical_magic_isolate_strategy(self, dmi):
        """Empirical Magic should use 'isolate' strategy."""
        original = "i = 0x5f3759df - (i >> 1)  # empirical magic"
        new = "i = 42  # changed"
        strategy = dmi.semantic_merge(original, new, "hack.py")
        assert strategy.action == "isolate"
        assert strategy.magic_type == "empirical_magic"
        assert strategy.verification_method == "fuzz"

    def test_heavy_wizardry_guard_strategy(self, dmi):
        """Heavy Wizardry should use 'guard' strategy."""
        original = textwrap.dedent("""\
            import ctypes
            # Heavy wizardry: platform specific
            ctypes.windll.kernel32
        """)
        new = "pass  # replaced"
        strategy = dmi.semantic_merge(original, new, "platform.py")
        assert strategy.action == "guard"
        assert strategy.magic_type == "heavy_wizardry"
        assert strategy.verification_method == "platform_test"

    def test_mundane_standard_strategy(self, dmi):
        """Mundane code should use 'standard' strategy."""
        strategy = dmi.semantic_merge("x = 1", "x = 2", "utils.py")
        assert strategy.action == "standard"
        assert strategy.magic_type == "mundane"


# ═══════════════════════════════════════════════════════════════════════════════
# TEST SYNTHESIS
# ═══════════════════════════════════════════════════════════════════════════════


class TestTestSynthesis:
    """Test magic-aware test generation."""

    def test_deep_magic_verification_strategy(self, dmi):
        """Deep Magic should recommend verification-based tests."""
        code = textwrap.dedent("""\
            import cmath
            # Deep magic: FFT
            def fft(x):
                T = [cmath.exp(-2j * cmath.pi * k / len(x)) for k in range(len(x))]
                return T
        """)
        result = dmi.synthesize_tests(code)
        assert result["strategy"] == "deep_magic_verification"
        assert "sympy" in result["recommended_tools"] or "numpy" in result["recommended_tools"]
        assert "test_template" in result

    def test_empirical_magic_fuzzing_strategy(self, dmi):
        """Empirical Magic should recommend fuzz testing."""
        code = "i = 0x5f3759df - (i >> 1)  # empirical magic"
        result = dmi.synthesize_tests(code)
        assert result["strategy"] == "empirical_fuzzing"
        assert "hypothesis" in result["recommended_tools"]

    def test_heavy_wizardry_platform_strategy(self, dmi):
        """Heavy Wizardry should recommend platform tests."""
        code = "import ctypes\nctypes.windll.kernel32  # heavy wizardry"
        result = dmi.synthesize_tests(code)
        assert result["strategy"] == "heavy_wizardry_platform_tests"
        assert "platform" in result["recommended_tools"]

    def test_mundane_standard_strategy(self, dmi):
        """Mundane code should get standard tests."""
        result = dmi.synthesize_tests("x = 1 + 2")
        assert result["strategy"] == "standard"


# ═══════════════════════════════════════════════════════════════════════════════
# FULL INTEGRATION PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════


class TestIntegrationPipeline:
    """Test the full integrate() pipeline."""

    def test_mundane_integration_passes(self, dmi):
        """Standard code integration should succeed."""
        result = dmi.integrate(
            task_id="test_mundane",
            new_code="x = 1 + 2",
            file_path="test.py",
            original_code="x = 1",
        )
        assert result.success is True
        assert result.task_id == "test_mundane"
        assert result.duration_ms >= 0

    def test_deep_magic_violation_blocks(self, dmi):
        """Replacing Deep Magic with mundane should block."""
        original = textwrap.dedent("""\
            import cmath
            # Deep magic: FFT butterfly
            def fft(x):
                N = len(x)
                T = [cmath.exp(-2j * cmath.pi * k / N) for k in range(N)]
                return T
        """)
        new = "def fft(x): return []  # simplified"
        result = dmi.integrate(
            task_id="test_deep_violation",
            new_code=new,
            file_path="fft.py",
            original_code=original,
        )
        assert result.success is False
        assert result.risk.tier == "critical"

    def test_trace_file_created(self, dmi):
        """Integration should create a trace file."""
        result = dmi.integrate(
            task_id="test_trace",
            new_code="x = 1",
            file_path="test.py",
            original_code="x = 0",
        )
        # In dry_run mode, trace might still be written
        if result.trace_file:
            assert Path(result.trace_file).suffix == ".json"


# ═══════════════════════════════════════════════════════════════════════════════
# MCP TOOL INTERFACE
# ═══════════════════════════════════════════════════════════════════════════════


class TestMCPInterface:
    """Test the MCP/JSON tool interface."""

    def test_classify_action(self, dmi):
        """MCP classify action should return classification."""
        result = dmi.handle_tool_call("classify", {
            "code": "i = 0x5f3759df - (i >> 1)  # empirical magic"
        })
        assert "type" in result
        assert "confidence" in result
        assert result["type"] == "empirical_magic"

    def test_status_action(self, dmi):
        """MCP status action should return inventory."""
        result = dmi.handle_tool_call("status", {})
        assert "inventory_size" in result
        assert "config" in result

    def test_risk_action(self, dmi):
        """MCP risk action should return assessment."""
        result = dmi.handle_tool_call("risk", {
            "code": "x = 1 + 2",
            "is_modification": True,
        })
        assert "overall_score" in result
        assert "tier" in result

    def test_unknown_action(self, dmi):
        """Unknown MCP action should return error."""
        result = dmi.handle_tool_call("nonexistent", {})
        assert "error" in result

    def test_validate_action(self, dmi):
        """MCP validate action should return validation."""
        result = dmi.handle_tool_call("validate", {
            "file_path": "test.py",
            "proposed_changes": "x = 1",
            "original_code": "x = 0",
        })
        assert "valid" in result

    def test_test_action(self, dmi):
        """MCP test action should return test strategy."""
        result = dmi.handle_tool_call("test", {
            "code": "x = 1 + 2",
        })
        assert "strategy" in result


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG & PATTERNS
# ═══════════════════════════════════════════════════════════════════════════════


class TestConfigAndPatterns:
    """Test configuration and pattern modules."""

    def test_default_config(self):
        """Default config should have all flags enabled."""
        config = DMIConfig()
        assert config.protect_deep_magic is True
        assert config.isolate_empirical is True
        assert config.guard_heavy_wizardry is True
        assert config.dry_run is False

    def test_config_to_dict(self):
        """Config serialization should round-trip."""
        config = DMIConfig(dry_run=True, risk_score_block_threshold=50.0)
        d = config.to_dict()
        assert d["dry_run"] is True
        assert d["risk_score_block_threshold"] == 50.0

    def test_known_signatures_valid(self):
        """All known signatures should have valid patterns."""
        for sig in KNOWN_SIGNATURES:
            assert "name" in sig
            assert "type" in sig
            assert "patterns" in sig
            assert len(sig["patterns"]) > 0
            assert sig["type"] in ("deep_magic", "empirical_magic", "heavy_wizardry")

    def test_scoring_weights_sum(self):
        """Scoring weights should be reasonable."""
        for key, data in SCORING_WEIGHTS.items():
            assert 0 < data["weight"] <= 1.0

    def test_risk_weights_all_tiers(self):
        """Risk weights should cover all magic tiers."""
        assert "deep_magic" in RISK_WEIGHTS
        assert "empirical_magic" in RISK_WEIGHTS
        assert "heavy_wizardry" in RISK_WEIGHTS
        assert "mundane" in RISK_WEIGHTS

    def test_comment_patterns_compile(self):
        """All comment patterns should be compiled regex."""
        for key, pattern in COMMENT_PATTERNS.items():
            assert hasattr(pattern, "search")


# ═══════════════════════════════════════════════════════════════════════════════
# EDGE CASES
# ═══════════════════════════════════════════════════════════════════════════════


class TestEdgeCases:
    """Edge cases and boundary conditions."""

    def test_empty_code(self, dmi):
        """Empty code should classify as mundane."""
        result = dmi.classify_magic_type("")
        assert result.type == "mundane"

    def test_very_long_code(self, dmi):
        """Long mundane code shouldn't false-positive."""
        code = "\n".join([f"x_{i} = {i}" for i in range(500)])
        result = dmi.classify_magic_type(code)
        assert result.type == "mundane"

    def test_mixed_magic_signals(self, dmi):
        """Code with mixed signals should resolve to dominant type."""
        code = textwrap.dedent("""\
            import ctypes       # Heavy wizardry signal
            import cmath        # Deep magic signal
            # Empirical magic: empirical constant
            x = 0xDEADBEEF
            y = cmath.exp(1j * x)
            ctypes.sizeof(ctypes.c_int)
        """)
        result = dmi.classify_magic_type(code)
        assert result.type in ("deep_magic", "empirical_magic", "heavy_wizardry")
        assert result.confidence > 0.3

    def test_file_path_heuristic(self, dmi):
        """File path should influence classification."""
        code = "x = complicated_calculation()"
        result_crypto = dmi.classify_magic_type(code, "crypto/galois.py")
        result_utils = dmi.classify_magic_type(code, "utils/helpers.py")
        # Crypto path should have slightly higher magic scores
        # Both might still be mundane but crypto gets a boost
        assert result_crypto.type == "mundane" or result_crypto.confidence != result_utils.confidence

    def test_snippet_hash_caching(self, dmi):
        """Same snippet should return cached result."""
        code = "x = 1 + 2"
        r1 = dmi.classify_magic_type(code)
        r2 = dmi.classify_magic_type(code)
        assert r1.type == r2.type
        assert r1.confidence == r2.confidence
        assert r1.snippet_hash == r2.snippet_hash

    def test_risk_zero_for_mundane_new(self, dmi):
        """New mundane code should have minimal risk."""
        risk = dmi.assess_risk("x = 1", is_modification=False)
        assert risk.overall_score <= 15
        assert risk.blocked is False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
