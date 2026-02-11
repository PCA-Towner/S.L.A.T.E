#!/usr/bin/env python3
# Modified: 2026-02-10T18:00:00Z | Author: COPILOT | Change: Initial DMI patterns module
"""
DMI Patterns — Regex, AST, and Heuristic Libraries
====================================================
Pattern definitions for classifying code into the three magic tiers:
- Deep Magic (theoretical/mathematical)
- Empirical Magic (unexplained/empirical)
- Heavy Wizardry (hardware/platform-specific)

Based on The Jargon File (catb.org/jargon) terminology:
  "Deep Magic" — code derived from arcane theoretical knowledge
  "Empirical Magic" — code that works but nobody knows why
  "Heavy Wizardry" — code exploiting obscure hardware/OS behavior
"""

import re
from typing import Any, Pattern

# ═══════════════════════════════════════════════════════════════════════════════
# COMMENT/DOCSTRING KEYWORDS — explicit annotations by developers
# ═══════════════════════════════════════════════════════════════════════════════

# Phrases that developers use to flag their own magic
COMMENT_KEYWORDS: dict[str, list[str]] = {
    "deep_magic": [
        "deep magic", "theoretical", "provably correct", "formal proof",
        "by induction", "QED", "lemma", "theorem", "invariant",
        "mathematically equivalent", "optimal bound", "information-theoretic",
        "number theory", "Galois", "category theory", "group homomorphism",
        "Fourier", "spectral", "eigenvalue", "convolution theorem",
    ],
    "empirical_magic": [
        "empirical magic", "magic number", "hack", "voodoo", "dark arts",
        "don't touch", "nobody knows why", "do not modify", "cursed",
        "here be dragons", "I have no idea", "unexplained", "witchcraft",
        "cargo cult", "duct tape", "works but", "empirical constant",
        "magic constant", "magic begins here", "arcane",
    ],
    "heavy_wizardry": [
        "heavy wizardry", "wizardry", "platform-specific", "undocumented",
        "ABI", "calling convention", "register allocation", "cache line",
        "memory barrier", "fence", "intrinsic", "SIMD", "vectorized",
        "inline asm", "assembly", "syscall", "ioctl", "epoll edge",
        "page table", "TLB", "DMA", "PCIe", "MMIO",
    ],
}

# Compiled regex for comment scanning
COMMENT_PATTERNS: dict[str, Pattern] = {
    magic_type: re.compile(
        r"|".join(re.escape(kw) for kw in keywords),
        re.IGNORECASE,
    )
    for magic_type, keywords in COMMENT_KEYWORDS.items()
}


# ═══════════════════════════════════════════════════════════════════════════════
# IMPORT PATTERNS — what modules indicate which magic tier
# ═══════════════════════════════════════════════════════════════════════════════

DEEP_MAGIC_IMPORTS = re.compile(
    r"\b(?:sympy|scipy\.fft|scipy\.signal|scipy\.linalg|numpy\.fft|"
    r"numpy\.linalg|galois|pynacl|cryptography\.hazmat|"
    r"sage|gmpy2|mpmath|fractions|decimal|primesieve|"
    r"networkx\.algorithms|torch\.fft|tensorflow\.signal)\b"
)

EMPIRICAL_MAGIC_IMPORTS = re.compile(
    r"\b(?:struct\.pack|struct\.unpack|ctypes\.cast|"
    r"ctypes\.POINTER|array\.array|memoryview|mmap\.mmap|"
    r"dis\.dis|opcode|bytecode|types\.CodeType)\b"
)

HEAVY_WIZARDRY_IMPORTS = re.compile(
    r"\b(?:ctypes|cffi|pycuda|numba\.cuda|pyopencl|"
    r"mmap|fcntl|termios|signal\.|win32api|win32con|"
    r"winerror|winreg|platform\.|cpuinfo|psutil\.cpu|"
    r"resource\.|sysconfig|multiprocessing\.shared_memory)\b"
)


# ═══════════════════════════════════════════════════════════════════════════════
# CODE STRUCTURE PATTERNS — AST-level and textual indicators
# ═══════════════════════════════════════════════════════════════════════════════

DEEP_MAGIC_CODE_PATTERNS = re.compile(
    r"|".join([
        r"complex\s*\(",                      # Complex number arithmetic
        r"cmath\.",                            # Complex math operations
        r"modular.*inverse|pow\(.*,\s*-1,",   # Modular arithmetic
        r"matrix.*multiply|matmul|@\s*",      # Matrix operations
        r"polynomial|poly1d|polyfit",          # Polynomial operations
        r"for.*range.*for.*range.*for.*range", # Triple nested loops (math kernels)
        r"lambda.*lambda",                     # Higher-order functions
        r"recurrence|memoize.*fibonacci",      # Recurrence relations
        r"log2?\(|ln\(|exp\(",                 # Logarithmic/exponential
        r"prime|sieve|totient|euler",          # Number theory
    ]),
    re.IGNORECASE,
)

EMPIRICAL_MAGIC_CODE_PATTERNS = re.compile(
    r"|".join([
        r"0x[0-9a-fA-F]{6,}",                 # Large hex constants
        r">> \d+ & 0x",                        # Bit manipulation chains
        r"\*\s*\(\s*(?:int|long|float)\s*\*\)", # Type punning via pointer cast
        r"union\s*{",                           # Union type punning
        r"__builtin__|__slots__|__reduce__",   # Dunder manipulation
        r"sys\._getframe|inspect\.currentframe", # Frame introspection
        r"gc\.get_referrers|gc\.get_objects",   # GC manipulation
        r"import importlib.*exec_module",       # Dynamic module loading
        r"compile\(.*exec\b",                   # Runtime code compilation
        r"pickle\.loads|marshal\.loads",        # Deserialization tricks
    ]),
    re.IGNORECASE,
)

HEAVY_WIZARDRY_CODE_PATTERNS = re.compile(
    r"|".join([
        r"sys\.platform\s*==",                  # Platform checks
        r"os\.name\s*==",                       # OS detection
        r"platform\.machine\(\)",               # Architecture detection
        r"#ifdef|#ifndef|#pragma",              # Preprocessor directives
        r"__asm__|asm\s*volatile",              # Inline assembly
        r"CDLL|windll|oledll",                 # Foreign function interface
        r"_ctypes|_struct|_socket",            # CPython internal modules
        r"socket\.SO_REUSEPORT",               # Platform-specific socket opts
        r"os\.O_DIRECT|O_NOATIME",             # Linux-specific file flags
        r"SetConsoleMode|GetStdHandle",        # Win32 API calls
        r"epoll|kqueue|iocp|IOCP",             # Platform-specific I/O
        r"prctl|seccomp|ptrace",               # Linux syscall manipulation
    ]),
    re.IGNORECASE,
)


# ═══════════════════════════════════════════════════════════════════════════════
# KNOWN MAGIC SIGNATURES — fingerprints of specific famous code snippets
# ═══════════════════════════════════════════════════════════════════════════════

KNOWN_SIGNATURES: list[dict] = [
    {
        "name": "Quake III Fast Inverse Square Root",
        "type": "empirical_magic",
        "confidence": 0.99,
        "patterns": [
            re.compile(r"0x5f3759df", re.IGNORECASE),
            re.compile(r"evil\s*floating\s*point\s*bit\s*level\s*hack", re.IGNORECASE),
        ],
        "description": "The legendary fast inverse square root from Quake III Arena. "
                       "Uses integer bit manipulation of IEEE 754 floats.",
    },
    {
        "name": "Duff's Device",
        "type": "empirical_magic",
        "confidence": 0.95,
        "patterns": [
            re.compile(r"switch\s*\(.*%\s*8\).*case\s+0:.*do\s*{", re.DOTALL),
        ],
        "description": "Tom Duff's loop-unrolling trick via interlaced switch/do-while. "
                       "Legal C, but an affront to structured programming.",
    },
    {
        "name": "Cooley-Tukey FFT Butterfly",
        "type": "deep_magic",
        "confidence": 0.95,
        "patterns": [
            re.compile(r"(?:butterfly|radix.?2).*(?:twiddle|omega|W_N)", re.IGNORECASE),
            re.compile(r"bit.?revers(?:al|e).*(?:permut|swap)", re.IGNORECASE),
        ],
        "description": "Cooley-Tukey FFT butterfly — the foundation of fast spectral analysis. "
                       "Deep Magic from number theory and polynomial evaluation.",
    },
    {
        "name": "AES S-Box Generation",
        "type": "deep_magic",
        "confidence": 0.95,
        "patterns": [
            re.compile(r"s.?box.*(?:affine|inverse|GF|rijndael)", re.IGNORECASE),
            re.compile(r"0x63.*0x7c.*0x77.*0x7b", re.IGNORECASE),  # AES S-Box header bytes
        ],
        "description": "AES Rijndael S-Box — constructed via Galois field GF(2^8) inversion "
                       "followed by affine transformation. Pure Deep Magic from abstract algebra.",
    },
    {
        "name": "x86 CPUID Detection",
        "type": "heavy_wizardry",
        "confidence": 0.90,
        "patterns": [
            re.compile(r"cpuid|__get_cpuid|cpuinfo.*flags", re.IGNORECASE),
        ],
        "description": "CPU feature detection via CPUID instruction — determines available "
                       "instruction set extensions (SSE, AVX, etc.).",
    },
    {
        "name": "Windows SEH / VEH",
        "type": "heavy_wizardry",
        "confidence": 0.90,
        "patterns": [
            re.compile(r"AddVectoredExceptionHandler|__try.*__except", re.IGNORECASE),
            re.compile(r"SetUnhandledExceptionFilter|EXCEPTION_RECORD", re.IGNORECASE),
        ],
        "description": "Windows Structured/Vectored Exception Handling — undocumented "
                       "internal exception dispatch mechanisms.",
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# SCORING WEIGHTS — how much each signal contributes to classification
# ═══════════════════════════════════════════════════════════════════════════════

# Modified: 2026-02-11T02:00:00Z | Author: COPILOT | Change: Fix type annotation to accept float | str values
# Modified: 2026-02-11T02:05:00Z | Author: COPILOT | Change: Use Any inner type to avoid union arithmetic errors
SCORING_WEIGHTS: dict[str, dict[str, Any]] = {
    "comment_keyword": {"weight": 0.30, "description": "Developer's own annotation"},
    "import_pattern": {"weight": 0.20, "description": "Module imports"},
    "code_pattern": {"weight": 0.25, "description": "Code structure/syntax"},
    "known_signature": {"weight": 0.40, "description": "Known classic pattern match"},
    "complexity": {"weight": 0.10, "description": "Cyclomatic complexity signal"},
    "embedding_similarity": {"weight": 0.15, "description": "Semantic similarity to known examples"},
}


# ═══════════════════════════════════════════════════════════════════════════════
# RISK WEIGHTS — per-tier risk multipliers
# ═══════════════════════════════════════════════════════════════════════════════

# Modified: 2026-02-11T02:00:00Z | Author: COPILOT | Change: Fix type annotation to accept float | str values
# Modified: 2026-02-11T02:05:00Z | Author: COPILOT | Change: Use Any inner type to avoid union arithmetic errors
RISK_WEIGHTS: dict[str, dict[str, Any]] = {
    "deep_magic": {
        "base_risk": 60.0,
        "modification_penalty": 25.0,
        "description": "High base risk — theoretical invariants are fragile. "
                       "Modification penalty if refactored without proof.",
    },
    "empirical_magic": {
        "base_risk": 75.0,
        "modification_penalty": 30.0,
        "description": "Highest base risk — behavior is empirical, not proven. "
                       "Any change may break the 'magic'.",
    },
    "heavy_wizardry": {
        "base_risk": 65.0,
        "modification_penalty": 20.0,
        "description": "High risk due to platform dependence. Fallbacks can "
                       "mitigate, but testing requires target hardware.",
    },
    "mundane": {
        "base_risk": 10.0,
        "modification_penalty": 5.0,
        "description": "Normal code — standard engineering risk.",
    },
}
