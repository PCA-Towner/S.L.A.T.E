#!/usr/bin/env python3
"""
SLATE Media Generator
=====================
Generates animated GIF and video assets using SLATE design tokens.
Implements Spec 031: Animated Media & Video Assets.

Dependencies:
    pip install pillow imageio

Usage:
    python slate/slate_media_generator.py --type hero
    python slate/slate_media_generator.py --type micro
"""

import os
import json
import logging
import math
from pathlib import Path
from typing import List, Tuple, Dict, Any

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import imageio.v3 as iio
except ImportError:
    print("Error: Missing dependencies. Run: pip install pillow imageio")
    exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("slate.media")

# Constants
PHI = 1.6180339887
WORKSPACE_ROOT = Path(__file__).parent.parent
ASSETS_DIR = WORKSPACE_ROOT / "docs" / "pages" / "assets" / "animated"
TOKENS_FILE = WORKSPACE_ROOT / "design-tokens.json"

# SLATE Palette (Hardcoded fallback if tokens fail to load)
PALETTE = {
    "bgRoot": "#050505",
    "bgSurface": "#0a0a0a",
    "primary": "#4ade80",      # Green
    "primaryDark": "#22c55e",
    "accent": "#4ade80",
    "copper": "#B87333",       # Copper
    "copperGlow": "rgba(184, 115, 51, 0.4)",
    "blueprintBg": "#0D1B2A",  # Navy
    "blueprintLine": "#1B3A4B",
    "blueprintNode": "#E0FBFC",
    "textPrimary": "#ffffff",
    "textSecondary": "#a3a3a3",
    "stoneBase": "#2A2D2F",
    "stoneVein": "#6B7075"
}

class SlateMediaGenerator:
    """Generates animated GIFs based on SLATE design tokens."""

    def __init__(self):
        self.output_dir = ASSETS_DIR
        self._ensure_dirs()
        self.tokens = self._load_tokens()

    def _ensure_dirs(self):
        """Create output directories."""
        for subdir in ["hero", "demos", "micro", "status"]:
            (self.output_dir / subdir).mkdir(parents=True, exist_ok=True)

    def _load_tokens(self) -> Dict[str, Any]:
        """Load design tokens from JSON file."""
        if TOKENS_FILE.exists():
            try:
                data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
                return data.get("tokens", {}) # Simplified access
            except Exception as e:
                logger.warning(f"Failed to load tokens: {e}")
        return {}

    def _create_base_image(self, width: int, height: int, color: str = PALETTE["bgRoot"]) -> Image.Image:
        """Create a new RGBA image."""
        return Image.new("RGBA", (width, height), color)

    def generate_micro_gear_spin(self) -> Path:
        """Generate micro-gear-spin.gif (Loading indicator)."""
        width, height = 64, 64
        frames = []
        duration_sec = 2.0
        fps = 30
        total_frames = int(duration_sec * fps)
        
        center = (width // 2, height // 2)
        radius = 24
        teeth = 8
        tooth_depth = 4
        
        for i in range(total_frames):
            img = self._create_base_image(width, height, (0, 0, 0, 0)) # Transparent
            draw = ImageDraw.Draw(img)
            
            angle = (360 * i / total_frames)
            
            # Draw gear
            # Simple gear shape: Circle with teeth
            # Draw teeth first
            for t in range(teeth):
                theta = math.radians(angle + (t * 360 / teeth))
                # Tooth calculation
                tx = center[0] + (radius + tooth_depth) * math.cos(theta)
                ty = center[1] + (radius + tooth_depth) * math.sin(theta)
                
                # Draw tooth as a small rectangle or line
                # Simplified: Draw thick line from center to tip
                start_x = center[0] + (radius - 2) * math.cos(theta)
                start_y = center[1] + (radius - 2) * math.sin(theta)
                
                draw.line([(start_x, start_y), (tx, ty)], fill=PALETTE["copper"], width=6)

            # Draw main body ring
            bbox = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
            draw.ellipse(bbox, outline=PALETTE["copper"], width=3)
            
            # Inner circle (stone fill)
            inner_r = radius - 6
            bbox_inner = (center[0] - inner_r, center[1] - inner_r, center[0] + inner_r, center[1] + inner_r)
            draw.ellipse(bbox_inner, fill=PALETTE["stoneBase"])
            
            frames.append(img)

        output_path = self.output_dir / "micro" / "micro-gear-spin.gif"
        # Convert to P mode for GIF optimization
        # frames = [f.convert("P", palette=Image.ADAPTIVE) for f in frames]
        
        # Save using imageio
        iio.imwrite(output_path, frames, duration=(1000/fps), loop=0)
        logger.info(f"Generated {output_path}")
        return output_path

    def generate_hero_ignition(self) -> Path:
        """Generate hero-slate-ignition.gif (Landing page hero)."""
        width, height = 800, 400
        frames = []
        duration_sec = 4.0
        fps = 15 # Lower FPS for hero to save size
        total_frames = int(duration_sec * fps)
        
        # Font setup (try to find system font or default)
        try:
            # Try loading a nice font, fallback to default
            font = ImageFont.truetype("arial.ttf", 80)
        except IOError:
            font = ImageFont.load_default()

        text = "S.L.A.T.E."
        # Calculate text size using textbbox (newer PIL) or textsize (older)
        dummy_draw = ImageDraw.Draw(Image.new("RGB", (1,1)))
        try:
            bbox = dummy_draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
        except AttributeError:
            text_w, text_h = dummy_draw.textsize(text, font=font)

        text_pos = ((width - text_w) // 2, (height - text_h) // 2)

        for i in range(total_frames):
            # Phase 1: Background Fade In (0-30%)
            # Phase 2: Text Carve (30-60%)
            # Phase 3: Copper Glow (60-100%)
            
            progress = i / total_frames
            
            # Base Layer: Stone Texture (Approximated with noise/gradient)
            # Simple gray gradient for now
            bg_color = (20, 20, 20, 255) # Near black
            img = self._create_base_image(width, height, bg_color)
            draw = ImageDraw.Draw(img)
            
            # Draw Grid (Blueprint effect) - fades in at end
            grid_alpha = int(255 * max(0, (progress - 0.7) / 0.3))
            if grid_alpha > 0:
                grid_color = PALETTE["blueprintLine"]
                # Convert hex to RGB and add alpha? PIL handles strings mostly, but for alpha we need tuple
                # Simplified: dashed lines
                step = 40
                for x in range(0, width, step):
                    draw.line([(x, 0), (x, height)], fill="#1B3A4B", width=1)
                for y in range(0, height, step):
                    draw.line([(0, y), (width, y)], fill="#1B3A4B", width=1)

            # Draw Text
            # 0-0.3: Invisible
            # 0.3-0.6: Dark Gray (Carved)
            # 0.6-1.0: Copper Outline (Ignition)
            
            if progress > 0.3:
                # Carve
                carve_color = PALETTE["stoneBase"]
                draw.text(text_pos, text, font=font, fill=carve_color)
                
            if progress > 0.6:
                # Ignition (Copper glow)
                glow_strength = (progress - 0.6) / 0.4
                # Simulate glow with outline opacity?
                # Draw outline
                draw.text(text_pos, text, font=font, fill=None, stroke_width=2, stroke_fill=PALETTE["copper"])
                
                # Add "sparks" or veins?
                # Draw random lines extending from text center
                cx, cy = width//2, height//2
                for k in range(5):
                    angle = (i * 10 + k * 72) % 360
                    rad = math.radians(angle)
                    ex = cx + math.cos(rad) * (150 * glow_strength)
                    ey = cy + math.sin(rad) * (150 * glow_strength)
                    draw.line([(cx, cy), (ex, ey)], fill=PALETTE["copper"], width=1)

            frames.append(img)

        output_path = self.output_dir / "hero" / "hero-slate-ignition.gif"
        iio.imwrite(output_path, frames, duration=(1000/fps), loop=0)
        logger.info(f"Generated {output_path}")
        return output_path

    def generate_all(self):
        """Generate all defined assets."""
        self.generate_micro_gear_spin()
        self.generate_hero_ignition()
        # Add placeholders for others if needed

if __name__ == "__main__":
    generator = SlateMediaGenerator()
    generator.generate_all()
    print("Media generation complete.")
