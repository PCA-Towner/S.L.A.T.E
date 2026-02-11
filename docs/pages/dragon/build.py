#!/usr/bin/env python3
"""Build forge.bundle.js by concatenating game JS files in dependency order."""

import pathlib

HERE = pathlib.Path(__file__).parent
# Modified: 2026-02-10T20:00:00-05:00 | Author: Claude Opus 4.6 | Change: Use src/ dir (js/ locked by VS Code), add fallback
JS_DIR = HERE / "src"
if not JS_DIR.exists():
    JS_DIR = HERE / "js"  # Fallback to original
BUNDLE = HERE.parent / "js" / "forge.bundle.js"

# Order matters — dependencies first
# Modified: 2026-02-12T07:50:00Z | Author: COPILOT | Change: Add lighting.js to build pipeline
FILES = [
    JS_DIR / "renderer.js",    # No deps
    JS_DIR / "systems.js",     # No deps
    JS_DIR / "audio.js",       # Web Audio API synthesizer (no deps)
    JS_DIR / "lighting.js",    # Offscreen lightmap dynamic lighting (no deps)
    JS_DIR / "rooms.js",       # Uses DungeonRoom (standalone)
    JS_DIR / "combat.js",      # References systems
    JS_DIR / "map.js",         # DungeonMap — depends on DungeonSystem from rooms.js
    JS_DIR / "game.js",        # Main entry — depends on all above
]

def build():
    parts = [
        "// forge.bundle.js — auto-generated, do not edit directly",
        "// Built from docs/pages/dragon/js/*.js — Project Phoenix",
        "'use strict';",
        "",
    ]
    for f in FILES:
        if not f.exists():
            print(f"  SKIP: {f.name} (not found)")
            continue
        parts.append(f"// ── {f.name} {'─' * (60 - len(f.name))}")
        parts.append(f.read_text(encoding="utf-8"))
        parts.append("")
        print(f"  Added: {f.name} ({f.stat().st_size} bytes)")

    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_text("\n".join(parts), encoding="utf-8")
    print(f"\n  Bundle: {BUNDLE} ({BUNDLE.stat().st_size} bytes)")

if __name__ == "__main__":
    build()
