#!/usr/bin/env python3
# Modified: 2026-02-10T18:00:00Z | Author: COPILOT | Change: Initial DMI configuration module
"""
DMI Configuration
=================
Configuration dataclass and defaults for the Deep Magic Integrator.

Thresholds, feature flags, and tiered handling policies for:
- Deep Magic (theoretical preservation)
- Empirical Magic (empirical isolation)
- Heavy Wizardry (platform guardianship)
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DMIConfig:
    """Configuration for the Deep Magic Integrator.

    Attributes:
        protect_deep_magic: When True, refuse to refactor Deep Magic without
            explicit human approval. Default True.
        isolate_empirical: Wrap Empirical Magic in isolation boundaries with
            runtime warnings. Default True.
        guard_heavy_wizardry: Insert platform guards and fallback paths
            around Heavy Wizardry. Default True.
        classification_confidence_threshold: Minimum confidence (0-1) to
            auto-classify code. Below this, flag for human review.
        risk_score_block_threshold: Risk score (0-100) above which changes
            are blocked without human approval.
        dry_run: When True, generate changes but don't apply them.
        enable_symbolic_verification: Use sympy for Deep Magic equivalence
            checks (requires sympy).
        enable_fuzz_testing: Use hypothesis for Empirical Magic fuzz testing
            (requires hypothesis).
        max_complexity_threshold: Cyclomatic complexity above which code
            is flagged for review.
        trace_dir: Directory for DMI audit traces.
        magic_inventory_file: JSON file tracking all classified magic.
        embedding_model: Sentence-transformer model for semantic similarity.
        known_classics: Dict mapping classic magic patterns to their types.
    """

    # Feature flags
    protect_deep_magic: bool = True
    isolate_empirical: bool = True
    guard_heavy_wizardry: bool = True

    # Thresholds
    classification_confidence_threshold: float = 0.7
    risk_score_block_threshold: float = 75.0
    max_complexity_threshold: int = 25

    # Modes
    dry_run: bool = False
    enable_symbolic_verification: bool = True
    enable_fuzz_testing: bool = True
    human_approval_required: bool = False

    # Paths (relative to workspace root)
    trace_dir: str = ".dmi_traces"
    magic_inventory_file: str = ".dmi_magic_inventory.json"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"

    # Known classic patterns — canonical examples from The Jargon File
    known_classics: dict = field(default_factory=lambda: {
        # Empirical Magic — works, but nobody fully understands why
        "quake_inv_sqrt": {
            "type": "empirical_magic",
            "pattern": "0x5f3759df",
            "description": "Quake III fast inverse square root — bit-level floating "
                           "point hack. Original attributed to John Carmack / Greg Walsh.",
            "reference": "https://en.wikipedia.org/wiki/Fast_inverse_square_root",
        },
        "duffs_device": {
            "type": "empirical_magic",
            "pattern": "switch.*case.*do.*while",
            "description": "Duff's device — interlaced switch/loop for unrolled copying. "
                           "Tom Duff, 1983. Legal C but deeply confusing.",
            "reference": "https://en.wikipedia.org/wiki/Duff%27s_device",
        },
        "xorshift_rng": {
            "type": "empirical_magic",
            "pattern": r"x\s*\^=\s*x\s*<<|x\s*\^=\s*x\s*>>",
            "description": "XorShift PRNG — George Marsaglia's ultra-fast pseudorandom "
                           "generator using only XOR and shifts.",
        },

        # Deep Magic — based on esoteric theoretical knowledge
        "fft_butterfly": {
            "type": "deep_magic",
            "pattern": r"butterfly|twiddle.*factor|cooley.*tukey|bit.*reversal",
            "description": "FFT butterfly network — Cooley-Tukey algorithm. Fundamental "
                           "to signal processing, cryptography, and polynomial multiplication.",
        },
        "karatsuba": {
            "type": "deep_magic",
            "pattern": r"karatsuba|divide.*conquer.*multiply",
            "description": "Karatsuba multiplication — sub-quadratic integer multiplication "
                           "via divide-and-conquer. O(n^1.585) vs O(n^2).",
        },
        "miller_rabin": {
            "type": "deep_magic",
            "pattern": r"miller.?rabin|strong.*pseudoprime|witness",
            "description": "Miller-Rabin primality test — probabilistic primality testing "
                           "based on Fermat's little theorem and quadratic residues.",
        },
        "galois_field": {
            "type": "deep_magic",
            "pattern": r"galois|gf\s*\(\s*2|irreducible.*polynomial",
            "description": "Galois field arithmetic — finite field operations used in "
                           "error-correcting codes (Reed-Solomon) and AES.",
        },

        # Heavy Wizardry — platform/hardware-specific dark arts
        "sse_avx_intrinsics": {
            "type": "heavy_wizardry",
            "pattern": r"_mm\d*_|__m128|__m256|__m512|_mm_set|_mm_load|simd",
            "description": "SSE/AVX SIMD intrinsics — Intel/AMD vector instruction "
                           "wrappers. Extremely platform-specific.",
        },
        "inline_assembly": {
            "type": "heavy_wizardry",
            "pattern": r"__asm__|asm\s*\(|asm\s*volatile",
            "description": "Inline assembly — direct CPU instruction embedding. "
                           "Platform, ABI, and compiler-version dependent.",
        },
        "mmap_tricks": {
            "type": "heavy_wizardry",
            "pattern": r"mmap\(|MAP_ANONYMOUS|MAP_HUGETLB|PROT_EXEC",
            "description": "mmap tricks — memory-mapped I/O with exotic flags. "
                           "OS-specific, can create executable memory regions.",
        },
        "cache_line_padding": {
            "type": "heavy_wizardry",
            "pattern": r"cache.?line|alignas\(64\)|__attribute__.*aligned|padding.*64",
            "description": "Cache-line padding/alignment — prevents false sharing in "
                           "concurrent code. Architecture-dependent (typically 64 bytes).",
        },
    })

    def to_dict(self) -> dict:
        """Serialize config to dict for JSON/YAML output."""
        return {
            "protect_deep_magic": self.protect_deep_magic,
            "isolate_empirical": self.isolate_empirical,
            "guard_heavy_wizardry": self.guard_heavy_wizardry,
            "classification_confidence_threshold": self.classification_confidence_threshold,
            "risk_score_block_threshold": self.risk_score_block_threshold,
            "max_complexity_threshold": self.max_complexity_threshold,
            "dry_run": self.dry_run,
            "enable_symbolic_verification": self.enable_symbolic_verification,
            "enable_fuzz_testing": self.enable_fuzz_testing,
            "human_approval_required": self.human_approval_required,
            "trace_dir": self.trace_dir,
            "magic_inventory_file": self.magic_inventory_file,
            "embedding_model": self.embedding_model,
            "known_classics_count": len(self.known_classics),
        }
