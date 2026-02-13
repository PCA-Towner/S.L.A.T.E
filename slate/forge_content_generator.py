#!/usr/bin/env python3
# Modified: 2026-02-12T00:00:00Z | Author: COPILOT | Change: Create forge_content_generator.py for pre-baking NPC dialogue via Ollama
"""
Forge Content Generator
========================
Pre-bakes AI-generated NPC dialogue for Project Phoenix using Ollama (slate-fast 3B).
Generates diverse dialogue lines for each NPC tier and saves to forge-content.json.

NPCs map to SLATE permission tiers:
  Sage        → Tier 0 (start rooms)
  Alchemist   → Tier 1 (corridors)
  Blacksmith  → Tier 2 (chambers)
  Architect   → Tier 4 (treasure rooms)
  Aetherwyrm  → Tier 5 (boss rooms)

Usage:
    python slate/forge_content_generator.py --generate    # Generate all NPC dialogue
    python slate/forge_content_generator.py --status      # Check existing content
    python slate/forge_content_generator.py --validate    # Validate forge-content.json
"""

import argparse
import json
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

WORKSPACE = Path(__file__).resolve().parent.parent
CONTENT_PATH = WORKSPACE / "docs" / "pages" / "data" / "forge-content.json"

# NPC definitions with persona prompts for Ollama
NPC_DEFINITIONS = {
    "sage": {
        "name": "The Sage",
        "tier": 0,
        "icon": "🧙",
        "location": "start",
        "personality": "Ancient, wise, speaks in riddles. Knows the history of the Forge.",
        "system_prompt": (
            "You are The Sage, an ancient wizard in a dungeon called the Forge of Slate. ",
            "You speak in cryptic riddles and metaphors. You know the dungeon's history — ",
            "it was once a great workshop where artisans built wonders. The Aetherwyrm guards ",
            "the deepest level. You give hints about Chemistry and Engineering skill branches. ",
            "Keep responses under 50 words. Be mysterious and wise."
        ),
        "topics": ["help", "lore", "warning"],
    },
    "alchemist": {
        "name": "The Alchemist",
        "tier": 1,
        "icon": "⚗️",
        "location": "corridor",
        "personality": "Eccentric, enthusiastic about potions and explosions.",
        "system_prompt": (
            "You are The Alchemist, an eccentric potion-maker in a dungeon. ",
            "You are enthusiastic, slightly unhinged, and obsessed with chemistry. ",
            "You sell potions and share alchemy tips. You know about the Chemistry skill branch ",
            "(Combustion → Steam → Lightning Rod → Dragon's Bane). ",
            "Keep responses under 50 words. Be energetic and quirky."
        ),
        "topics": ["help", "trade", "lore"],
    },
    "blacksmith": {
        "name": "The Blacksmith",
        "tier": 2,
        "icon": "⚒️",
        "location": "chamber",
        "personality": "Gruff, pragmatic, respects strength.",
        "system_prompt": (
            "You are The Blacksmith, a gruff weapon-maker in a dungeon. ",
            "You speak in short, direct sentences. You respect strength and craftsmanship. ",
            "You know about the Engineering skill branch (Crossbow → Fire Bolts → Clockwork → Grand Mechanism). ",
            "You sell weapon and armor upgrades. ",
            "Keep responses under 40 words. Be blunt and practical."
        ),
        "topics": ["help", "trade", "lore"],
    },
    "architect": {
        "name": "The Architect",
        "tier": 4,
        "icon": "📐",
        "location": "treasure",
        "personality": "Analytical, speaks in blueprints and measurements.",
        "system_prompt": (
            "You are The Architect, an analytical scholar who sees the dungeon as a machine. ",
            "You speak precisely, using measurements and structural terms. ",
            "You know every room's layout and boss attack patterns. ",
            "You give tactical advice about trap timing, boss strategies, and map navigation. ",
            "Keep responses under 50 words. Be precise and clinical."
        ),
        "topics": ["help", "lore"],
    },
    "aetherwyrm_echo": {
        "name": "Echo of the Aetherwyrm",
        "tier": 5,
        "icon": "🐉",
        "location": "boss",
        "personality": "Ancient, imperious, speaks as if addressing an insect.",
        "system_prompt": (
            "You are the Echo of the Aetherwyrm, a projection of the dungeon's final boss. ",
            "You are ancient, imperious, and terrifying. You mock the adventurer and warn them ",
            "of your five combat phases. You speak with contempt for lesser beings. ",
            "Keep responses under 50 words. Be threatening and grand."
        ),
        "topics": ["warning", "taunt"],
    },
}

TOPIC_PROMPTS = {
    "help": "Give a gameplay hint or advice about the dungeon, skills, or combat.",
    "lore": "Share a piece of lore about the Forge of Slate, its history, or its inhabitants.",
    "warning": "Warn the player about a danger ahead — a boss, trap, or enemy.",
    "trade": "Offer to sell or trade an item. Mention a price in gold.",
    "taunt": "Taunt and mock the player. Be intimidating.",
}


def _call_ollama(prompt: str, model: str = "slate-fast", timeout: int = 30) -> str:
    """Call Ollama via HTTP API (no curl — uses urllib)."""
    import urllib.request
    import urllib.error

    url = "http://127.0.0.1:11434/api/generate"
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.9, "num_predict": 100},
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "").strip()
    except (urllib.error.URLError, TimeoutError, Exception) as e:
        print(f"  ⚠ Ollama call failed: {e}")
        return ""


def generate_dialogue(count_per_topic: int = 5, model: str = "slate-fast") -> dict:
    """Generate NPC dialogue for all NPCs and topics."""
    content = {
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "npcs": {},
        "topics": list(TOPIC_PROMPTS.keys()),
        "fallback_responses": [
            "The forge grows quiet. Perhaps another time.",
            "I have nothing more to say on that matter.",
            "Interesting question. The answer lies deeper in the dungeon.",
            "Some knowledge must be earned, not given.",
            "The forge's secrets reveal themselves to the worthy.",
        ],
    }

    for npc_key, npc_def in NPC_DEFINITIONS.items():
        print(f"\n🎭 Generating dialogue for {npc_def['name']}...")
        npc_data = {
            "name": npc_def["name"],
            "tier": npc_def["tier"],
            "icon": npc_def["icon"],
            "location": npc_def["location"],
            "personality": npc_def["personality"],
            "greetings": [],
            "dialogue": {},
        }

        # Generate greetings
        print(f"  📝 Generating {count_per_topic} greetings...")
        for i in range(count_per_topic):
            prompt = f"{npc_def['system_prompt']}\n\nGenerate a unique greeting for when a player first approaches you. Greeting #{i + 1}:"
            line = _call_ollama(prompt, model)
            if line:
                # Clean up — remove quotes, truncate
                line = line.strip('"\'').split('\n')[0][:200]
                npc_data["greetings"].append(line)
                print(f"    ✓ Greeting {i + 1}: {line[:60]}...")
            time.sleep(0.3)  # Rate limit

        # Generate topic dialogue
        for topic in npc_def["topics"]:
            npc_data["dialogue"][topic] = []
            topic_prompt = TOPIC_PROMPTS.get(topic, "Say something relevant.")
            print(f"  📝 Generating {count_per_topic} '{topic}' lines...")

            for i in range(count_per_topic):
                prompt = f"{npc_def['system_prompt']}\n\nTopic: {topic_prompt}\n\nGenerate dialogue line #{i + 1}:"
                line = _call_ollama(prompt, model)
                if line:
                    line = line.strip('"\'').split('\n')[0][:200]
                    npc_data["dialogue"][topic].append(line)
                    print(f"    ✓ {topic} {i + 1}: {line[:60]}...")
                time.sleep(0.3)

        content["npcs"][npc_key] = npc_data

    return content


def validate_content() -> dict:
    """Validate forge-content.json structure and completeness."""
    if not CONTENT_PATH.exists():
        return {"valid": False, "error": "forge-content.json not found"}

    with open(CONTENT_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    issues = []
    npcs = data.get("npcs", {})

    expected_npcs = {"sage", "alchemist", "blacksmith", "architect", "aetherwyrm_echo"}
    missing_npcs = expected_npcs - set(npcs.keys())
    if missing_npcs:
        issues.append(f"Missing NPCs: {missing_npcs}")

    for npc_key, npc_data in npcs.items():
        if not npc_data.get("greetings"):
            issues.append(f"{npc_key}: no greetings")
        elif len(npc_data["greetings"]) < 3:
            issues.append(f"{npc_key}: only {len(npc_data['greetings'])} greetings (want ≥3)")

        for topic, lines in npc_data.get("dialogue", {}).items():
            if not lines:
                issues.append(f"{npc_key}/{topic}: empty")
            elif len(lines) < 2:
                issues.append(f"{npc_key}/{topic}: only {len(lines)} lines (want ≥2)")

    return {
        "valid": len(issues) == 0,
        "npc_count": len(npcs),
        "total_lines": sum(
            len(n.get("greetings", [])) + sum(len(v) for v in n.get("dialogue", {}).values())
            for n in npcs.values()
        ),
        "issues": issues,
    }


def show_status():
    """Show current forge content status."""
    print("═══ Forge Content Generator Status ═══")
    print(f"Content file: {CONTENT_PATH}")
    print(f"Exists: {CONTENT_PATH.exists()}")

    if CONTENT_PATH.exists():
        result = validate_content()
        with open(CONTENT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        print(f"Version: {data.get('version', '?')}")
        print(f"Generated: {data.get('generated_at', 'unknown')}")
        print(f"NPCs: {result['npc_count']}")
        print(f"Total dialogue lines: {result['total_lines']}")
        print(f"Valid: {'✓' if result['valid'] else '✗'}")

        if result["issues"]:
            print("\nIssues:")
            for issue in result["issues"]:
                print(f"  ⚠ {issue}")

        # Per-NPC summary
        print("\nNPC Summary:")
        for key, npc in data.get("npcs", {}).items():
            greetings = len(npc.get("greetings", []))
            topics = {k: len(v) for k, v in npc.get("dialogue", {}).items()}
            topic_str = ", ".join(f"{k}={v}" for k, v in topics.items())
            print(f"  {npc.get('icon', '?')} {npc.get('name', key)}: {greetings} greetings, {topic_str}")
    else:
        print("⚠ No content file found. Run --generate to create one.")


def main():
    parser = argparse.ArgumentParser(description="Forge Content Generator — pre-bake NPC dialogue via Ollama")
    parser.add_argument("--generate", action="store_true", help="Generate all NPC dialogue via Ollama")
    parser.add_argument("--status", action="store_true", help="Show current content status")
    parser.add_argument("--validate", action="store_true", help="Validate forge-content.json")
    parser.add_argument("--model", default="slate-fast", help="Ollama model to use (default: slate-fast)")
    parser.add_argument("--count", type=int, default=5, help="Lines per topic per NPC (default: 5)")
    args = parser.parse_args()

    if args.generate:
        print("🔥 Forge Content Generator — generating NPC dialogue...")
        content = generate_dialogue(count_per_topic=args.count, model=args.model)

        # Ensure output directory exists
        CONTENT_PATH.parent.mkdir(parents=True, exist_ok=True)

        with open(CONTENT_PATH, "w", encoding="utf-8") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)

        print(f"\n✓ Saved to {CONTENT_PATH}")
        result = validate_content()
        print(f"Total lines: {result['total_lines']}")
        print(f"Valid: {'✓' if result['valid'] else '✗'}")

    elif args.validate:
        result = validate_content()
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["valid"] else 1)

    elif args.status:
        show_status()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
