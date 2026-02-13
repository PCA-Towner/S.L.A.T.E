#!/usr/bin/env python3
# Copyright (c) 2024-2026 Daniel Perry. All Rights Reserved.
# Licensed under EOSL-1.0. See LICENSE for details.
# S.L.A.T.E. — Synchronized Living Architecture for Transformation and Evolution
# Modified: 2026-02-09T20:00:00Z | Author: Claude Opus 4.6 | Change: Unify colors with .slate_identity/design-tokens.json
# Purpose: M3 Material + Awwwards-inspired design token generator for SLATE dashboards
"""
SLATE Generative UI Design System
==================================
Procedural design token generator combining:
- Google Material Design 3 (M3) color system & elevation tokens
- Awwwards-trend analysis: editorial grids, kinetic typography, geometric art
- Anthropic geometric patterns: crystalline forms, tessellations, depth fields
- SLATE brand identity: agentic AI, dual-GPU, orchestration metaphors

Generates CSS custom properties, SVG patterns, and theme configurations
that can be injected into the dashboard HTML at build time.
"""

import colorsys
import json
import math
import os
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

WORKSPACE_ROOT = Path(__file__).parent.parent

# ═══════════════════════════════════════════════════════════════════════════════
# M3 TONAL PALETTE GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

class M3TonalPalette:
    """
    Generates Material Design 3 tonal palettes from a seed color.
    Based on HCT (Hue, Chroma, Tone) color space approximation.
    Reference: https://m3.material.io/styles/color/system/overview
    """

    TONES = [0, 4, 6, 10, 12, 17, 20, 22, 24, 25, 30, 35, 40, 50, 60, 70, 80, 87, 90, 92, 94, 95, 96, 98, 99, 100]

    @staticmethod
    def hex_to_hsl(hex_color: str) -> Tuple[float, float, float]:
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16) / 255, int(hex_color[2:4], 16) / 255, int(hex_color[4:6], 16) / 255
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        return h * 360, s, l

    @staticmethod
    def hsl_to_hex(h: float, s: float, l: float) -> str:
        r, g, b = colorsys.hls_to_rgb(h / 360, l, s)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    @classmethod
    def generate(cls, seed_hex: str) -> Dict[int, str]:
        """Generate tonal palette from seed color."""
        h, s, _ = cls.hex_to_hsl(seed_hex)
        palette = {}
        for tone in cls.TONES:
            lightness = tone / 100
            # M3: reduce chroma at extremes, preserve hue
            chroma = s * (1 - abs(2 * lightness - 1) * 0.3)
            chroma = max(0, min(1, chroma))
            palette[tone] = cls.hsl_to_hex(h, chroma, lightness)
        return palette

# ═══════════════════════════════════════════════════════════════════════════════
# SLATE DESIGN TOKENS
# ═══════════════════════════════════════════════════════════════════════════════

class SlateDesignTokens:
    """
    Core SLATE design token system.

    Design philosophy (Awwwards 2025-2026 + ASUS ProArt Design Language):
    - Editorial minimalism with bold typography
    - Geometric depth through layered surfaces
    - Kinetic micro-interactions
    - Data-dense but spatially breathable layouts
    - Dark-first: true black with copper/white accents
    - Anthropic crystalline geometry for backgrounds

    Color strategy (ASUS ProArt + Anthropic inspired):
    - Primary: True black (#0a0a0a) → professional-grade substrate
    - Accent: Copper/bronze (#B87333) → ProArt precision engineering aesthetic
    - Secondary: Warm white (#F5F0EB) → clean readability on dark surfaces
    - Neutral: Cool charcoal grays → infrastructure depth
    - Semantic: Muted professional traffic-light system
    """

    # Modified: 2026-02-09T20:00:00Z | Author: Claude Opus 4.6 | Change: Align with .slate_identity/design-tokens.json
    # SLATE Brand Colors — Unified with design-tokens.json source of truth
    BRAND = {
        "primary": "#1A1816",       # Warm near-black — premium substrate (design-tokens.json)
        "accent": "#B85A3C",        # Warm rust — brand signature (design-tokens.json)
        "accent_light": "#D4785A",  # Light rust — hover states
        "accent_dark": "#8B4530",   # Dark rust — pressed states
        "secondary": "#5D5D74",     # Gray-purple — subtle depth (design-tokens.json)
        "tertiary": "#6B8E23",      # Olive — organic growth (design-tokens.json)
        "surface": "#221F1D",       # Warm dark — card surfaces
        "surface_elevated": "#2A2624",
        "surface_highest": "#34302E",
        "neutral": "#3F3B38",       # Warm charcoal — subtle elevation
        "white": "#E8E2DE",         # Warm white — primary text
        "white_dim": "#CAC4BF",     # Warm gray — secondary text
        "white_muted": "#4D4845",   # Muted warm — tertiary text
    }

    # Semantic Colors — Vibrant fintech status (high contrast on black)
    SEMANTIC = {
        "success": "#22C55E",       # Vibrant green — active/success
        "warning": "#F59E0B",       # Amber — pending/caution
        "error": "#EF4444",         # Red — error/critical
        "info": "#06B6D4",          # Cyan — informational
    }

    # Glassmorphism tokens (2026 dark glass aesthetic)
    GLASS = {
        "bg": "rgba(0,0,0,0.6)",
        "bg_elevated": "rgba(10,10,10,0.8)",
        "border": "rgba(255,255,255,0.06)",
        "border_hover": "rgba(255,255,255,0.12)",
        "blur": "24px",
        "saturate": "1.2",
        "shine": "linear-gradient(135deg, rgba(255,255,255,0.1) 0%, transparent 50%)",
    }

    # Ambient gradients (floating light orbs)
    AMBIENT = {
        "copper": "radial-gradient(ellipse 50% 50% at 50% 0%, rgba(184,115,51,0.15), transparent 70%)",
        "blue": "radial-gradient(ellipse 40% 40% at 80% 80%, rgba(59,130,246,0.1), transparent 60%)",
        "violet": "radial-gradient(ellipse 30% 30% at 20% 70%, rgba(139,92,246,0.08), transparent 50%)",
    }

    @classmethod
    def generate_tokens(cls, theme: str = "dark") -> Dict[str, str]:
        """Generate CSS custom property values for the given theme."""
        M3TonalPalette.generate(cls.BRAND["primary"])
        M3TonalPalette.generate(cls.BRAND["accent"])
        M3TonalPalette.generate(cls.BRAND["neutral"])

        if theme == "dark":
            return {
                # ═══════════════════════════════════════════════════════════════
                # SURFACES — Warm Dark Foundation (design-tokens.json)
                # ═══════════════════════════════════════════════════════════════
                "--sl-bg-root": "#1A1816",
                "--sl-bg-surface": "#221F1D",
                "--sl-bg-surface-dim": "#141210",
                "--sl-bg-surface-bright": "#3A3634",
                "--sl-bg-container": "#221F1D",
                "--sl-bg-container-high": "#2A2624",
                "--sl-bg-container-highest": "#34302E",
                "--sl-bg-inverse": "#E8E2DE",

                # ═══════════════════════════════════════════════════════════════
                # ELEVATION — Dark Glass Shadows with Ambient Glow
                # ═══════════════════════════════════════════════════════════════
                "--sl-elevation-1": "0 1px 3px rgba(0,0,0,0.5), 0 1px 2px rgba(0,0,0,0.3)",
                "--sl-elevation-2": "0 3px 6px rgba(0,0,0,0.5), 0 2px 4px rgba(0,0,0,0.3)",
                "--sl-elevation-3": "0 6px 12px rgba(0,0,0,0.5), 0 4px 8px rgba(0,0,0,0.3)",
                "--sl-elevation-4": "0 12px 24px rgba(0,0,0,0.5), 0 8px 16px rgba(0,0,0,0.3)",
                "--sl-elevation-5": "0 24px 48px rgba(0,0,0,0.6), 0 12px 24px rgba(0,0,0,0.4)",
                "--sl-glass-elevation": "0 8px 32px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.06)",

                # ═══════════════════════════════════════════════════════════════
                # TEXT — Warm White Hierarchy (design-tokens.json)
                # ═══════════════════════════════════════════════════════════════
                "--sl-text-primary": "#E8E2DE",
                "--sl-text-secondary": "#CAC4BF",
                "--sl-text-tertiary": "#4D4845",
                "--sl-text-disabled": "#3F3B38",
                "--sl-text-on-primary": "#FFFFFF",
                "--sl-text-on-accent": "#FFFFFF",

                # ═══════════════════════════════════════════════════════════════
                # PRIMARY ACCENT — Warm Rust (design-tokens.json)
                # ═══════════════════════════════════════════════════════════════
                "--sl-accent": "#B85A3C",
                "--sl-accent-light": "#D4785A",
                "--sl-accent-dark": "#8B4530",
                "--sl-accent-container": "rgba(184,90,60,0.12)",
                "--sl-accent-on-container": "#3D1E10",
                "--sl-accent-glow": "0 0 40px rgba(184,90,60,0.2)",

                # ═══════════════════════════════════════════════════════════════
                # SECONDARY — Gray-Purple (design-tokens.json)
                # ═══════════════════════════════════════════════════════════════
                "--sl-secondary": "#5D5D74",
                "--sl-secondary-light": "#7A7A94",
                "--sl-secondary-dark": "#424258",
                "--sl-secondary-container": "rgba(93,93,116,0.12)",
                "--sl-secondary-glow": "0 0 30px rgba(93,93,116,0.25)",

                # ═══════════════════════════════════════════════════════════════
                # TERTIARY — Olive Green (design-tokens.json)
                # ═══════════════════════════════════════════════════════════════
                "--sl-tertiary": "#6B8E23",
                "--sl-tertiary-light": "#8FBC3F",
                "--sl-tertiary-dark": "#4A6418",
                "--sl-tertiary-container": "rgba(107,142,35,0.12)",

                # ═══════════════════════════════════════════════════════════════
                # BORDERS — Subtle Glass Edges
                # ═══════════════════════════════════════════════════════════════
                "--sl-border": "rgba(255,255,255,0.06)",
                "--sl-border-variant": "rgba(255,255,255,0.12)",
                "--sl-border-focus": "#B85A3C",
                "--sl-outline": "rgba(255,255,255,0.04)",

                # ═══════════════════════════════════════════════════════════════
                # SEMANTIC STATUS — Vibrant Fintech
                # ═══════════════════════════════════════════════════════════════
                "--sl-success": cls.SEMANTIC["success"],
                "--sl-warning": cls.SEMANTIC["warning"],
                "--sl-error": cls.SEMANTIC["error"],
                "--sl-info": cls.SEMANTIC["info"],
                "--sl-success-container": "rgba(34,197,94,0.12)",
                "--sl-warning-container": "rgba(245,158,11,0.12)",
                "--sl-error-container": "rgba(239,68,68,0.12)",
                "--sl-info-container": "rgba(6,182,212,0.12)",
                "--sl-success-glow": "0 0 30px rgba(34,197,94,0.3)",
                "--sl-warning-glow": "0 0 30px rgba(245,158,11,0.3)",
                "--sl-error-glow": "0 0 30px rgba(239,68,68,0.3)",

                # ═══════════════════════════════════════════════════════════════
                # GLASSMORPHISM — Warm Dark Glass Aesthetic
                # ═══════════════════════════════════════════════════════════════
                "--sl-glass-bg": "rgba(26,24,22,0.6)",
                "--sl-glass-bg-elevated": "rgba(20,18,16,0.8)",
                "--sl-glass-border": cls.GLASS["border"],
                "--sl-glass-border-hover": cls.GLASS["border_hover"],
                "--sl-glass-blur": cls.GLASS["blur"],
                "--sl-glass-saturate": cls.GLASS["saturate"],
                "--sl-glass-shine": cls.GLASS["shine"],

                # ═══════════════════════════════════════════════════════════════
                # AMBIENT GRADIENTS — Floating Light Orbs (brand colors)
                # ═══════════════════════════════════════════════════════════════
                "--sl-ambient-copper": "radial-gradient(ellipse 50% 50% at 50% 0%, rgba(184,90,60,0.15), transparent 70%)",
                "--sl-ambient-blue": "radial-gradient(ellipse 40% 40% at 80% 80%, rgba(93,93,116,0.1), transparent 60%)",
                "--sl-ambient-violet": "radial-gradient(ellipse 30% 30% at 20% 70%, rgba(107,142,35,0.08), transparent 50%)",

                # ═══════════════════════════════════════════════════════════════
                # HOLOGRAPHIC — Premium Gradient Effects (brand palette)
                # ═══════════════════════════════════════════════════════════════
                "--sl-holo-gradient": "linear-gradient(135deg, #B85A3C, #5D5D74, #6B8E23)",
                "--sl-holo-text": "linear-gradient(90deg, #B85A3C 0%, #D4785A 25%, #5D5D74 50%, #6B8E23 75%, #B85A3C 100%)",

                # ═══════════════════════════════════════════════════════════════
                # TYPOGRAPHY — Stark Unified Mono (matches logo)
                # Modified: 2026-02-13T08:35:00-05:00 | Author: Gemini (Antigravity) | Change: All fonts → JetBrains Mono
                # ═══════════════════════════════════════════════════════════════
                "--sl-font-sans": "'JetBrains Mono', 'SF Mono', 'Cascadia Code', monospace",
                "--sl-font-mono": "'JetBrains Mono', 'SF Mono', 'Cascadia Code', monospace",
                "--sl-font-display": "'JetBrains Mono', 'SF Mono', 'Cascadia Code', monospace",

                # ═══════════════════════════════════════════════════════════════
                # SPACING — Golden Ratio (Fibonacci)
                # ═══════════════════════════════════════════════════════════════
                "--sl-space-1": "5px",
                "--sl-space-2": "8px",
                "--sl-space-3": "13px",
                "--sl-space-4": "21px",
                "--sl-space-5": "34px",
                "--sl-space-6": "55px",
                "--sl-space-8": "89px",

                # ═══════════════════════════════════════════════════════════════
                # RADII — Premium Curves
                # ═══════════════════════════════════════════════════════════════
                "--sl-radius-xs": "4px",
                "--sl-radius-sm": "8px",
                "--sl-radius-md": "12px",
                "--sl-radius-lg": "16px",
                "--sl-radius-xl": "24px",
                "--sl-radius-2xl": "32px",
                "--sl-radius-full": "9999px",

                # ═══════════════════════════════════════════════════════════════
                # MOTION — Premium 2026 Easing
                # ═══════════════════════════════════════════════════════════════
                "--sl-ease-standard": "cubic-bezier(0.4, 0, 0.2, 1)",
                "--sl-ease-decelerate": "cubic-bezier(0, 0, 0.2, 1)",
                "--sl-ease-accelerate": "cubic-bezier(0.4, 0, 1, 1)",
                "--sl-ease-emphasized": "cubic-bezier(0.2, 0, 0, 1)",
                "--sl-ease-expo-out": "cubic-bezier(0.16, 1, 0.3, 1)",
                "--sl-ease-spring": "cubic-bezier(0.34, 1.56, 0.64, 1)",
                "--sl-duration-fast": "150ms",
                "--sl-duration-normal": "300ms",
                "--sl-duration-slow": "500ms",
                "--sl-duration-ambient": "20s",
            }
        else:
            # Light theme variant (warm white + copper)
            return {
                "--sl-bg-root": "#FAF8F5",
                "--sl-bg-surface": "#F5F0EB",
                "--sl-bg-surface-dim": "#EDE8E3",
                "--sl-bg-surface-bright": "#FFFFFF",
                "--sl-bg-container": "#F0ECE7",
                "--sl-bg-container-high": "#F5F2EE",
                "--sl-bg-container-highest": "#FFFFFF",
                "--sl-bg-inverse": "#1a1a1a",

                "--sl-text-primary": "#1C1917",
                "--sl-text-secondary": "#44403C",
                "--sl-text-tertiary": "#78716C",
                "--sl-text-disabled": "#A8A29E",
                "--sl-text-on-primary": "#FAF8F5",
                "--sl-text-on-accent": "#FFFFFF",

                "--sl-accent": "#8B5E2B",
                "--sl-accent-dim": "#B87333",
                "--sl-accent-light": "#C9956B",
                "--sl-accent-container": "rgba(184,115,51,0.10)",
                "--sl-accent-on-container": "#6B4226",
                "--sl-accent-glow": "rgba(184,115,51,0.10)",

                "--sl-border": "rgba(0,0,0,0.08)",
                "--sl-border-variant": "rgba(0,0,0,0.05)",
                "--sl-border-focus": "#8B5E2B",
                "--sl-outline": "rgba(0,0,0,0.06)",

                "--sl-success": "#527A65",
                "--sl-warning": "#A67C3D",
                "--sl-error": "#9E5555",
                "--sl-info": "#5A8599",

                "--sl-glass-bg": "rgba(255, 255, 255, 0.80)",
                "--sl-glass-border": "rgba(184,115,51,0.10)",
                "--sl-glass-blur": "20px",
                "--sl-glass-saturate": "1.1",

                "--sl-font-sans": "'JetBrains Mono', 'Cascadia Code', 'Fira Code', monospace",
                "--sl-font-mono": "'JetBrains Mono', 'Cascadia Code', 'Fira Code', monospace",
                "--sl-font-display": "'JetBrains Mono', 'Cascadia Code', 'Fira Code', monospace",

                "--sl-space-1": "4px", "--sl-space-2": "8px", "--sl-space-3": "12px",
                "--sl-space-4": "16px", "--sl-space-5": "20px", "--sl-space-6": "24px",
                "--sl-space-8": "32px", "--sl-space-10": "40px", "--sl-space-12": "48px",
                "--sl-space-16": "64px",

                "--sl-radius-xs": "4px", "--sl-radius-sm": "8px", "--sl-radius-md": "12px",
                "--sl-radius-lg": "16px", "--sl-radius-xl": "28px", "--sl-radius-full": "9999px",

                "--sl-ease-standard": "cubic-bezier(0.2, 0, 0, 1)",
                "--sl-ease-decelerate": "cubic-bezier(0, 0, 0, 1)",
                "--sl-ease-accelerate": "cubic-bezier(0.3, 0, 1, 1)",
                "--sl-ease-emphasized": "cubic-bezier(0.2, 0, 0, 1)",
                "--sl-duration-short": "150ms",
                "--sl-duration-medium": "300ms",
                "--sl-duration-long": "500ms",
            }

    @classmethod
    def to_css(cls, theme: str = "dark") -> str:
        """Generate CSS :root block with all tokens."""
        tokens = cls.generate_tokens(theme)
        lines = [":root {"]
        for key, value in tokens.items():
            lines.append(f"    {key}: {value};")
        lines.append("}")
        return "\n".join(lines)

# ═══════════════════════════════════════════════════════════════════════════════
# GEOMETRIC PATTERN GENERATOR
# (Inspired by Anthropic's crystalline/geometric visual language)
# ═══════════════════════════════════════════════════════════════════════════════

class GeometricPatternGenerator:
    """
    Generates SVG geometric patterns for dashboard backgrounds.

    Inspired by:
    - Anthropic's tessellated neural-crystal motifs
    - Awwwards 2025: mesh gradients, voronoi cells, parametric grids
    - SLATE identity: interconnected nodes (agents, GPUs, workflows)
    """

    @staticmethod
    def constellation_grid(width: int = 1200, height: int = 800,
                           nodes: int = 40, seed: int = 42) -> str:
        """Generate a constellation/network pattern — interconnected nodes."""
        import random
        rng = random.Random(seed)
        points = [(rng.randint(20, width-20), rng.randint(20, height-20)) for _ in range(nodes)]

        lines_svg = []
        dots_svg = []

        # Connect nearby points (Delaunay-like)
        for i, (x1, y1) in enumerate(points):
            for j, (x2, y2) in enumerate(points):
                if i >= j:
                    continue
                dist = math.sqrt((x2-x1)**2 + (y2-y1)**2)
                if dist < 200:
                    opacity = max(0.02, 0.08 * (1 - dist/200))
                    lines_svg.append(
                        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                        f'stroke="rgba(184,115,51,{opacity:.3f})" stroke-width="0.4"/>'
                    )

        for x, y in points:
            r = rng.uniform(1, 2.5)
            opacity = rng.uniform(0.06, 0.25)
            dots_svg.append(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="rgba(184,115,51,{opacity:.2f})"/>'
            )

        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'preserveAspectRatio="xMidYMid slice">\n'
            f'  {"".join(lines_svg)}\n'
            f'  {"".join(dots_svg)}\n'
            f'</svg>'
        )

    @staticmethod
    def hex_mesh(size: int = 60, cols: int = 20, rows: int = 12) -> str:
        """Generate hexagonal mesh background pattern."""
        hexagons = []
        for row in range(rows):
            for col in range(cols):
                cx = col * size * 1.5
                cy = row * size * math.sqrt(3) + (size * math.sqrt(3) / 2 if col % 2 else 0)
                points = []
                for i in range(6):
                    angle = math.pi / 3 * i + math.pi / 6
                    px = cx + (size * 0.45) * math.cos(angle)
                    py = cy + (size * 0.45) * math.sin(angle)
                    points.append(f"{px:.1f},{py:.1f}")
                opacity = 0.02 + 0.015 * math.sin(col * 0.3 + row * 0.5)
                hexagons.append(
                    f'<polygon points="{" ".join(points)}" fill="none" '
                    f'stroke="rgba(184,115,51,{opacity:.3f})" stroke-width="0.4"/>'
                )
        w = cols * size * 1.5
        h = rows * size * math.sqrt(3)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" '
            f'preserveAspectRatio="xMidYMid slice">\n'
            f'  {"".join(hexagons)}\n'
            f'</svg>'
        )

    @staticmethod
    def crystalline_field(width: int = 1200, height: int = 800, facets: int = 25, seed: int = 7) -> str:
        """Generate crystalline/faceted background — Anthropic-style geometric art."""
        rng = random.Random(seed)
        triangles = []
        points = [(rng.randint(0, width), rng.randint(0, height)) for _ in range(facets)]
        # Add corners
        points.extend([(0,0), (width,0), (0,height), (width,height)])

        for i in range(len(points)):
            for j in range(i+1, len(points)):
                for k in range(j+1, len(points)):
                    x1,y1 = points[i]; x2,y2 = points[j]; x3,y3 = points[k]
                    # Only connect close triangles
                    side_a = math.sqrt((x2-x1)**2 + (y2-y1)**2)
                    side_b = math.sqrt((x3-x2)**2 + (y3-y2)**2)
                    side_c = math.sqrt((x1-x3)**2 + (y1-y3)**2)
                    if max(side_a, side_b, side_c) < 300:
                        opacity = rng.uniform(0.008, 0.03)
                        copper = rng.randint(90, 140)
                        triangles.append(
                            f'<polygon points="{x1},{y1} {x2},{y2} {x3},{y3}" '
                            f'fill="rgba(184,{copper},51,{opacity:.3f})" '
                            f'stroke="rgba(184,115,51,0.015)" stroke-width="0.4"/>'
                        )
                    if len(triangles) > 120:
                        break
                if len(triangles) > 120:
                    break
            if len(triangles) > 120:
                break

        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'preserveAspectRatio="xMidYMid slice">\n'
            f'  {"".join(triangles)}\n'
            f'</svg>'
        )

# ═══════════════════════════════════════════════════════════════════════════════
# WATCHMAKER PATTERN GENERATOR
# (Precision mechanism aesthetic for 3D dashboard)
# ═══════════════════════════════════════════════════════════════════════════════

class WatchmakerPatternGenerator:
    """
    Generates SVG watchmaker mechanism patterns for dashboard backgrounds.

    Design philosophy (Watchmaker Aesthetic - spec 012):
    - Precision: Every element serves a purpose, 4px grid alignment
    - Mechanism: Users see the system working — animated gears, flow lines
    - Depth: Information in discoverable layers (z-index hierarchy)
    - Function: Every UI element serves a specific purpose
    - Craft: Beauty emerges from functional perfection
    """

    @staticmethod
    def gear_svg(size: int = 100, teeth: int = 8, inner_radius: float = 0.35) -> str:
        """Generate a single gear SVG path for CSS/inline use."""
        center = size / 2
        outer_r = size * 0.45
        inner_r = size * inner_radius
        tooth_height = outer_r * 0.15

        points = []
        for i in range(teeth * 2):
            angle = (math.pi / teeth) * i - math.pi / 2
            if i % 2 == 0:
                # Tooth tip
                r = outer_r + tooth_height
            else:
                # Tooth valley
                r = outer_r
            x = center + r * math.cos(angle)
            y = center + r * math.sin(angle)
            points.append(f"{x:.1f},{y:.1f}")

        gear_path = " ".join(points)
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <polygon points="{gear_path}" fill="none" stroke="currentColor" stroke-width="2"/>
  <circle cx="{center}" cy="{center}" r="{inner_r}" fill="currentColor"/>
</svg>'''

    @staticmethod
    def gear_mechanism_bg(width: int = 1920, height: int = 1080, gear_count: int = 5, seed: int = 42) -> str:
        """Generate a background pattern of interlocking gears."""
        random.Random(seed)
        gears = []

        positions = [
            (0.05, 0.1, 120, 8),
            (0.08, 0.6, 80, 6),
            (0.85, 0.25, 150, 10),
            (0.9, 0.8, 100, 8),
            (0.4, 0.85, 60, 6),
        ]

        for i, (x_pct, y_pct, size, teeth) in enumerate(positions[:gear_count]):
            x = width * x_pct
            y = height * y_pct
            center = size / 2
            outer_r = size * 0.45
            tooth_height = outer_r * 0.15

            points = []
            for j in range(teeth * 2):
                angle = (math.pi / teeth) * j - math.pi / 2
                r = outer_r + tooth_height if j % 2 == 0 else outer_r
                px = center + r * math.cos(angle)
                py = center + r * math.sin(angle)
                points.append(f"{px:.1f},{py:.1f}")

            gear_path = " ".join(points)
            rotation_speed = 20 + i * 5
            direction = "-" if i % 2 else ""

            gears.append(f'''<g transform="translate({x:.0f},{y:.0f})" opacity="0.12">
    <animateTransform attributeName="transform" type="rotate" from="0 {center} {center}" to="{direction}360 {center} {center}" dur="{rotation_speed}s" repeatCount="indefinite" additive="sum"/>
    <polygon points="{gear_path}" fill="none" stroke="rgba(184,115,51,0.8)" stroke-width="3"/>
    <circle cx="{center}" cy="{center}" r="{size*0.15}" fill="rgba(184,115,51,0.6)"/>
</g>''')

        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">
  {chr(10).join(gears)}
</svg>'''

    @staticmethod
    def flow_line_pattern(width: int = 1200, height: int = 100, nodes: int = 5) -> str:
        """Generate a horizontal data flow line with animated pulses."""
        node_spacing = width / (nodes + 1)
        path_d = f"M 0,{height/2}"
        nodes_svg = []

        for i in range(nodes):
            x = node_spacing * (i + 1)
            path_d += f" L {x},{height/2}"
            nodes_svg.append(f'<circle cx="{x}" cy="{height/2}" r="6" fill="rgba(152,193,217,0.8)"/>')

        path_d += f" L {width},{height/2}"

        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">
  <defs>
    <linearGradient id="flowGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="rgba(152,193,217,0)"/>
      <stop offset="50%" stop-color="rgba(152,193,217,0.8)"/>
      <stop offset="100%" stop-color="rgba(152,193,217,0)"/>
    </linearGradient>
  </defs>
  <path d="{path_d}" fill="none" stroke="rgba(152,193,217,0.3)" stroke-width="2"/>
  <path d="{path_d}" fill="none" stroke="url(#flowGrad)" stroke-width="2" stroke-dasharray="20 40">
    <animate attributeName="stroke-dashoffset" from="0" to="-60" dur="1.5s" repeatCount="indefinite"/>
  </path>
  {chr(10).join(nodes_svg)}
</svg>'''

    @staticmethod
    def status_jewel_svg(size: int = 16, status: str = "active") -> str:
        """Generate a status jewel indicator."""
        colors = {
            "active": "#22C55E",
            "pending": "#F59E0B",
            "error": "#EF4444",
            "inactive": "#6B7280",
        }
        color = colors.get(status, colors["inactive"])
        center = size / 2

        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <defs>
    <radialGradient id="jewelGrad_{status}">
      <stop offset="30%" stop-color="{color}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{color}" stop-opacity="0.6"/>
    </radialGradient>
    <filter id="jewelGlow_{status}">
      <feGaussianBlur stdDeviation="1.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <circle cx="{center}" cy="{center}" r="{size*0.4}" fill="url(#jewelGrad_{status})" filter="url(#jewelGlow_{status})"/>
  <circle cx="{center*0.7}" cy="{center*0.7}" r="{size*0.1}" fill="rgba(255,255,255,0.4)"/>
</svg>'''

# ═══════════════════════════════════════════════════════════════════════════════
# LOGO GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

class SlateLogoGenerator:
    """
    Procedural SVG logo generator for S.L.A.T.E.

    Design concept: Layered hexagonal lattice with neural pathways —
    represents the "synchronized living architecture" of interconnected agents.
    """

    @staticmethod
    def generate(size: int = 128, variant: str = "full") -> str:
        """Generate SLATE logo SVG.

        Variants:
          - "full": Complete logo with text
          - "icon": Icon only (square, for favicons/avatars)
          - "wordmark": Text only
        """
        half = size / 2
        accent = "#B87333"     # Copper
        accent_dim = "#8B5E2B"  # Dark copper

        # Core hexagon shape
        hex_points = []
        for i in range(6):
            angle = math.pi / 3 * i - math.pi / 6
            hex_points.append((
                half + half * 0.65 * math.cos(angle),
                half + half * 0.65 * math.sin(angle)
            ))
        hex_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in hex_points)

        # Inner structure: 3 concentric rings of nodes
        inner_nodes = []
        for ring in range(3):
            r = half * (0.15 + ring * 0.18)
            count = 6 * (ring + 1)
            for i in range(count):
                angle = (2 * math.pi / count) * i + ring * 0.2
                cx = half + r * math.cos(angle)
                cy = half + r * math.sin(angle)
                node_r = 1.5 - ring * 0.3
                opacity = 0.8 - ring * 0.2
                inner_nodes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{node_r}" fill="{accent}" opacity="{opacity}"/>')

        # Neural connection lines
        connections = []
        for ring in range(2):
            r1 = half * (0.15 + ring * 0.18)
            r2 = half * (0.15 + (ring + 1) * 0.18)
            count = 6 * (ring + 1)
            for i in range(count):
                angle1 = (2 * math.pi / count) * i + ring * 0.2
                angle2 = (2 * math.pi / (count + 6)) * i + (ring + 1) * 0.2
                x1, y1 = half + r1 * math.cos(angle1), half + r1 * math.sin(angle1)
                x2, y2 = half + r2 * math.cos(angle2), half + r2 * math.sin(angle2)
                connections.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="{accent}" stroke-width="0.5" opacity="0.2"/>'
                )

        # Center glow
        center_glow = (
            f'<circle cx="{half}" cy="{half}" r="{half*0.12}" fill="url(#centerGlow)"/>'
            f'<circle cx="{half}" cy="{half}" r="{half*0.06}" fill="{accent}" opacity="0.9"/>'
        )

        if variant == "icon":
            return (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">\n'
                f'  <defs>\n'
                f'    <radialGradient id="centerGlow"><stop offset="0%" stop-color="{accent}" stop-opacity="0.5"/>'
                f'<stop offset="100%" stop-color="{accent}" stop-opacity="0"/></radialGradient>\n'
                f'    <linearGradient id="hexGrad" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="{accent}" stop-opacity="0.12"/>'
                f'<stop offset="100%" stop-color="{accent_dim}" stop-opacity="0.04"/></linearGradient>\n'
                f'  </defs>\n'
                f'  <polygon points="{hex_str}" fill="url(#hexGrad)" stroke="{accent}" stroke-width="1.2" opacity="0.7"/>\n'
                f'  {"".join(connections)}\n'
                f'  {"".join(inner_nodes)}\n'
                f'  {center_glow}\n'
                f'</svg>'
            )
        elif variant == "full":
            total_w = size + 220
            return (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {size}" width="{total_w}" height="{size}">\n'
                f'  <defs>\n'
                f'    <radialGradient id="centerGlow"><stop offset="0%" stop-color="{accent}" stop-opacity="0.5"/>'
                f'<stop offset="100%" stop-color="{accent}" stop-opacity="0"/></radialGradient>\n'
                f'    <linearGradient id="hexGrad" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="{accent}" stop-opacity="0.12"/>'
                f'<stop offset="100%" stop-color="{accent_dim}" stop-opacity="0.04"/></linearGradient>\n'
                f'  </defs>\n'
                f'  <polygon points="{hex_str}" fill="url(#hexGrad)" stroke="{accent}" stroke-width="1.2" opacity="0.7"/>\n'
                f'  {"".join(connections)}\n'
                f'  {"".join(inner_nodes)}\n'
                f'  {center_glow}\n'
                f'  <text x="{size + 16}" y="{half - 8}" fill="#F5F0EB" font-family="JetBrains Mono, monospace" '
                f'font-size="{size*0.28}" font-weight="700" letter-spacing="0.08em">S.L.A.T.E.</text>\n'
                f'  <text x="{size + 16}" y="{half + size*0.16}" fill="#78716C" font-family="JetBrains Mono, monospace" '
                f'font-size="{size*0.1}" font-weight="400" letter-spacing="0.15em">SYNCHRONIZED LIVING ARCHITECTURE</text>\n'
                f'</svg>'
            )
        else:
            return (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 60" width="400" height="60">\n'
                f'  <text x="0" y="38" fill="#F5F0EB" font-family="JetBrains Mono, monospace" '
                f'font-size="36" font-weight="700" letter-spacing="0.08em">S.L.A.T.E.</text>\n'
                f'  <text x="0" y="55" fill="#78716C" font-family="JetBrains Mono, monospace" '
                f'font-size="11" font-weight="400" letter-spacing="0.15em">SYNCHRONIZED LIVING ARCHITECTURE</text>\n'
                f'</svg>'
            )

# ═══════════════════════════════════════════════════════════════════════════════
# BUILD PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════

def build_design_assets(output_dir: str = None) -> Dict[str, str]:
    """Build all design assets and return paths."""
    if output_dir is None:
        output_dir = str(WORKSPACE_ROOT / "slate_web" / "generated")

    os.makedirs(output_dir, exist_ok=True)
    assets = {}

    # 1. Design tokens CSS
    dark_css = SlateDesignTokens.to_css("dark")
    light_css = SlateDesignTokens.to_css("light")
    tokens_path = os.path.join(output_dir, "tokens.css")
    with open(tokens_path, "w", encoding="utf-8") as f:
        f.write(f"/* SLATE Design Tokens - Generated {datetime.now(timezone.utc).isoformat()} */\n\n")
        f.write("/* Dark Theme (default) */\n")
        f.write(dark_css + "\n\n")
        f.write("/* Light Theme */\n")
        f.write("[data-theme='light'] " + light_css.replace(":root", "") + "\n")
    assets["tokens_css"] = tokens_path

    # 2. Logo variants
    for variant in ["icon", "full", "wordmark"]:
        logo_svg = SlateLogoGenerator.generate(128 if variant != "wordmark" else 60, variant)
        logo_path = os.path.join(output_dir, f"logo-{variant}.svg")
        with open(logo_path, "w", encoding="utf-8") as f:
            f.write(logo_svg)
        assets[f"logo_{variant}"] = logo_path

    # 3. Background patterns
    patterns = {
        "constellation": GeometricPatternGenerator.constellation_grid(),
        "hexmesh": GeometricPatternGenerator.hex_mesh(),
        "crystalline": GeometricPatternGenerator.crystalline_field(),
        "gears": WatchmakerPatternGenerator.gear_mechanism_bg(),
        "flowline": WatchmakerPatternGenerator.flow_line_pattern(),
    }
    for name, svg in patterns.items():
        pat_path = os.path.join(output_dir, f"pattern-{name}.svg")
        with open(pat_path, "w", encoding="utf-8") as f:
            f.write(svg)
        assets[f"pattern_{name}"] = pat_path

    # 4. Status jewel variants
    for status in ["active", "pending", "error", "inactive"]:
        jewel_svg = WatchmakerPatternGenerator.status_jewel_svg(16, status)
        jewel_path = os.path.join(output_dir, f"jewel-{status}.svg")
        with open(jewel_path, "w", encoding="utf-8") as f:
            f.write(jewel_svg)
        assets[f"jewel_{status}"] = jewel_path

    # 5. Token JSON export (for VS Code theme generation)
    tokens_json = SlateDesignTokens.generate_tokens("dark")
    json_path = os.path.join(output_dir, "tokens.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(tokens_json, f, indent=2)
    assets["tokens_json"] = json_path

    print(f"[SLATE Design System] Built {len(assets)} assets -> {output_dir}")
    return assets

if __name__ == "__main__":
    assets = build_design_assets()
    for name, path in assets.items():
        print(f"  {name}: {path}")
