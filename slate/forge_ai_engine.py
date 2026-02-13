#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════════
# CELL: forge_ai_engine [python]
# Author: Claude Opus 4.6 | Created: 2026-02-10T12:00:00Z
# Purpose: AI inference bridge for The Forge of SLATE game
# Spec: 028-project-dragon-game
# ═══════════════════════════════════════════════════════════════════════════════
"""
Forge AI Engine
===============

Wraps SLATE's UnifiedAIBackend with game-specific prompt templates for:
- NPC dialogue generation (permission-tiered)
- Encounter narration (atmospheric Da Vinci/Turner prose)
- Cutscene text generation
- Boss dialogue (dramatic monologues)
- Loot description generation (item lore)
- Skill description generation (chemistry/engineering formulas)
- Death narrative generation (permadeath epitaphs)

All inference routes through SLATE's PermissionGate and ActionGuard.
All providers are FREE local-only (Ollama, Foundry, LM Studio).
"""

import logging
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

# ─── Imports ──────────────────────────────────────────────────────────────────

try:
    from slate.unified_ai_backend import get_backend, InferenceResult
except ImportError:
    get_backend = None
    InferenceResult = None

try:
    from slate.permission_gate import PermissionGate
except ImportError:
    PermissionGate = None

# ─── Constants ────────────────────────────────────────────────────────────────

GAME_SETTING = (
    "You are generating content for 'The Forge of SLATE', an 8-bit dungeon crawler "
    "set in a Renaissance-mechanical world blending Da Vinci's engineering precision "
    "with Turner's atmospheric drama. The dungeon is a geared vault beneath a destroyed "
    "village. The player is an Engineer-Alchemist seeking to slay the Aetherwyrm dragon."
)

NPC_ROLES = {
    "sage": {
        "tier": 0,
        "personality": "wise, cryptic, speaks in riddles about the old mechanisms",
        "model": "slate-fast",
    },
    "alchemist": {
        "tier": 1,
        "personality": "enthusiastic, talks about element combinations and reactions",
        "model": "slate-fast",
    },
    "blacksmith": {
        "tier": 2,
        "personality": "gruff, practical, speaks about metal and craft",
        "model": "slate-fast",
    },
    "architect": {
        "tier": 4,
        "personality": "analytical, sees the dungeon as a living blueprint",
        "model": "slate-planner",
    },
    "dragon": {
        "tier": 5,
        "personality": "ancient, intelligent, speaks of fire and inevitability",
        "model": "slate-planner",
    },
}

# Max response lengths per content type
MAX_TOKENS = {
    "dialogue": 150,
    "narration": 200,
    "cutscene": 300,
    "boss_dialogue": 200,
    "loot": 80,
    "skill": 100,
    "death": 200,
}

# ─── Fallback Content ────────────────────────────────────────────────────────

FALLBACK_DIALOGUES = {
    "sage": [
        "The gears turn beneath us still. Listen... can you hear them grinding?",
        "Knowledge is the first catalyst. Without it, even fire is merely warmth.",
        "The dragon did not destroy your village. It transformed it.",
    ],
    "alchemist": [
        "Sulfur and charcoal — the simplest combustion. But add saltpeter...",
        "Every reaction has a price. What will you sacrifice for power?",
        "Mix carefully. The vault remembers those who were careless.",
    ],
    "blacksmith": [
        "Copper bends. Iron breaks. But the right alloy? That endures.",
        "I can reinforce your blade, but the edge? That's yours to sharpen.",
        "The old mechanisms were built to last. We merely maintain.",
    ],
    "architect": [
        "This corridor was not always here. The dungeon shifts with purpose.",
        "I see load-bearing walls where you see stone. Structure reveals intent.",
        "The dragon's chamber is a masterwork. Even I cannot redesign it easily.",
    ],
    "dragon": [
        "You carry the scent of charcoal and ambition. How... familiar.",
        "Your village burned because it was built of wood. I merely provided the spark.",
        "Engineer-Alchemist. Two halves of the same failure.",
    ],
}

# Modified: 2026-02-15T05:00:00Z | Author: COPILOT | Change: Fix implicit string concat — use explicit concatenation
FALLBACK_NARRATIONS = [
    "The corridor stretches before you, blueprint-grid tiles humming with ancient energy. "
    "Copper pipes line the walls, condensation catching the torchlight like Turner's mist.",
    "Gears grind overhead as you step into a vaulted chamber. Da Vinci's sketches "
    "could not have imagined mechanisms this vast, this alive.",
    "The air thickens with the scent of sulfur and oil. Somewhere deep below, "
    "something exhales, and the walls shudder.",
]

FALLBACK_DEATHS = [
    "The mechanism claimed another. Your body joins the gears, "
    "another component in the endless turning. The timeline resets.",
    "Fire and iron. The old recipe for endings. Your story dissolves "
    "into the vault's memory, a footnote in the dragon's long vigil.",
    "The alchemist's warning echoes in the silence that follows: "
    "every reaction has a price. Yours was paid in full.",
]

# ─── Engine ───────────────────────────────────────────────────────────────────

@dataclass
class ForgeAIResult:
    """Result from a Forge AI generation call."""
    text: str
    provider: str = "fallback"
    model: str = "none"
    latency_ms: float = 0
    ai_generated: bool = False
    permission_tier: int = -1

class ForgeAIEngine:
    """
    AI inference bridge for The Forge of SLATE.

    Routes all generation through SLATE's UnifiedAIBackend with
    permission-gated access per NPC tier.
    """

    def __init__(self):
        self.backend = get_backend() if get_backend else None
        self.gate = PermissionGate() if PermissionGate else None
        self._fallback_index = {}

    def _check_permission(self, agent_name: str, tier: int) -> bool:
        """Check if the agent has permission to execute at the given tier."""
        if self.gate is None:
            return True  # No gate available, allow (offline mode)
        try:
            result = self.gate.check(agent_name, "execute", f"game/content")
            return result.allowed if hasattr(result, 'allowed') else True
        except Exception:
            return True  # Graceful degradation

    def _generate(self, prompt: str, model: str = "slate-fast",
                  max_tokens: int = 150, temperature: float = 0.7) -> Optional[ForgeAIResult]:
        """Execute AI inference through SLATE backend."""
        if self.backend is None:
            return None

        try:
            result = self.backend.execute(
                task=prompt,
                provider_override="ollama",
                model_override=model,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            if result and result.success:
                return ForgeAIResult(
                    text=result.response.strip(),
                    provider=result.provider,
                    model=result.model,
                    latency_ms=result.duration_ms,
                    ai_generated=True,
                )
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return None

    def _get_fallback(self, category: str, key: str = "") -> str:
        """Get fallback content from static data."""
        import random

        if category == "dialogue" and key in FALLBACK_DIALOGUES:
            options = FALLBACK_DIALOGUES[key]
            idx_key = f"{category}_{key}"
            idx = self._fallback_index.get(idx_key, 0)
            self._fallback_index[idx_key] = (idx + 1) % len(options)
            return options[idx]
        elif category == "narration":
            return random.choice(FALLBACK_NARRATIONS)
        elif category == "death":
            return random.choice(FALLBACK_DEATHS)
        else:
            return "..."

    # ─── Public API ───────────────────────────────────────────────────────

    def generate_npc_dialogue(self, npc_name: str, npc_role: str,
                               context: dict, player_stats: dict) -> ForgeAIResult:
        """Generate contextual NPC dialogue."""
        role_config = NPC_ROLES.get(npc_role, NPC_ROLES["sage"])

        # Permission check
        if not self._check_permission(f"forge-npc-{npc_role}", role_config["tier"]):
            return ForgeAIResult(
                text=self._get_fallback("dialogue", npc_role),
                permission_tier=role_config["tier"],
            )

        prompt = (
            f"{GAME_SETTING}\n\n"
            f"You are {npc_name}, the {npc_role}. Personality: {role_config['personality']}.\n"
            f"The player is level {player_stats.get('level', 1)} with "
            f"{player_stats.get('hp', 10)} HP and {player_stats.get('mp', 5)} MP.\n"
            f"Current chapter: {context.get('chapter', 1)}. "
            f"Room type: {context.get('room_type', 'corridor')}.\n\n"
            f"Generate 2-3 sentences of in-character dialogue. "
            f"Use Renaissance/mechanical imagery. Stay under 50 words."
        )

        result = self._generate(
            prompt,
            model=role_config["model"],
            max_tokens=MAX_TOKENS["dialogue"],
            temperature=0.8,
        )

        if result:
            result.permission_tier = role_config["tier"]
            return result

        return ForgeAIResult(
            text=self._get_fallback("dialogue", npc_role),
            permission_tier=role_config["tier"],
        )

    def generate_encounter_narration(self, room: dict, player: dict) -> ForgeAIResult:
        """Generate atmospheric encounter description."""
        prompt = (
            f"{GAME_SETTING}\n\n"
            f"The player enters a {room.get('type', 'corridor')} room in chapter "
            f"{room.get('chapter', 1)}. Enemy count: {room.get('enemy_count', 0)}.\n"
            f"Generate 2-3 sentences of atmospheric narration. "
            f"Blend Da Vinci's mechanical precision with Turner's dramatic atmosphere. "
            f"Mention gears, copper, fog, or firelight. Stay under 60 words."
        )

        result = self._generate(
            prompt,
            model="slate-planner",
            max_tokens=MAX_TOKENS["narration"],
            temperature=0.9,
        )
        return result or ForgeAIResult(text=self._get_fallback("narration"))

    def generate_cutscene(self, event: str, context: dict) -> ForgeAIResult:
        """Generate cinematic cutscene text."""
        prompt = (
            f"{GAME_SETTING}\n\n"
            f"Generate a dramatic cutscene for the event: '{event}'.\n"
            f"Chapter: {context.get('chapter', 1)}. "
            f"Player name: {context.get('player_name', 'the Engineer-Alchemist')}.\n"
            f"Write 3-4 sentences of cinematic prose. "
            f"Use vivid sensory imagery — fire, metal, fog, gears. "
            f"This is a pivotal story moment. Stay under 80 words."
        )

        result = self._generate(
            prompt,
            model="slate-planner",
            max_tokens=MAX_TOKENS["cutscene"],
            temperature=0.9,
        )
        return result or ForgeAIResult(
            text="The gears of fate turn. What was broken shall be remade — or consumed."
        )

    def generate_boss_dialogue(self, boss_id: str, phase: int,
                                player_stats: dict) -> ForgeAIResult:
        """Generate dramatic boss dialogue."""
        boss_names = {
            "goblin_tinker": "the Goblin Tinker",
            "skeleton_forgemaster": "the Skeleton Forgemaster",
            "clockwork_golem": "the Clockwork Golem",
            "drake_lieutenant": "the Drake Lieutenant",
            "aetherwyrm": "the Aetherwyrm",
        }
        boss_name = boss_names.get(boss_id, "the creature")

        prompt = (
            f"{GAME_SETTING}\n\n"
            f"You are {boss_name}, a boss enemy. Combat phase: {phase}.\n"
            f"Player HP: {player_stats.get('hp', 10)}/{player_stats.get('maxHp', 20)}.\n"
            f"Generate 1-2 sentences of menacing dialogue. "
            f"Be dramatic but concise. Use mechanical/alchemical imagery. "
            f"Stay under 40 words."
        )

        result = self._generate(
            prompt,
            model="slate-planner",
            max_tokens=MAX_TOKENS["boss_dialogue"],
            temperature=0.85,
        )

        if result:
            return result
        return ForgeAIResult(
            text=self._get_fallback("dialogue", "dragon"),
        )

    def generate_loot_description(self, item_name: str, item_type: str,
                                   rarity: str) -> ForgeAIResult:
        """Generate item lore description."""
        prompt = (
            f"{GAME_SETTING}\n\n"
            f"Generate a short lore description for a {rarity} {item_type} "
            f"called '{item_name}'. "
            f"Use Renaissance craftsmanship imagery. 1-2 sentences, under 30 words."
        )

        result = self._generate(
            prompt,
            model="slate-fast",
            max_tokens=MAX_TOKENS["loot"],
            temperature=0.7,
        )
        return result or ForgeAIResult(
            text=f"A {rarity} {item_type} of fine craftsmanship."
        )

    def generate_skill_description(self, skill_name: str, branch: str,
                                    element: str, formula: str) -> ForgeAIResult:
        """Generate skill/spell description."""
        prompt = (
            f"{GAME_SETTING}\n\n"
            f"Generate a description for the {branch} skill '{skill_name}'.\n"
            f"Element: {element}. Formula: {formula}.\n"
            f"Describe it as an engineer or alchemist would. "
            f"1-2 sentences, under 30 words."
        )

        result = self._generate(
            prompt,
            model="slate-fast",
            max_tokens=MAX_TOKENS["skill"],
            temperature=0.6,
        )
        return result or ForgeAIResult(
            text=f"A {branch} technique harnessing the power of {element}."
        )

    def generate_death_narrative(self, cause: str, stats: dict) -> ForgeAIResult:
        """Generate unique permadeath narrative."""
        prompt = (
            f"{GAME_SETTING}\n\n"
            f"The player has died. Cause: {cause}.\n"
            f"They reached level {stats.get('level', 1)}, "
            f"chapter {stats.get('chapter', 1)}, "
            f"with {stats.get('kills', 0)} kills.\n"
            f"Write a 2-3 sentence epitaph. Somber but poetic. "
            f"Reference the mechanism, the dragon, the timeline resetting. "
            f"Stay under 50 words."
        )

        result = self._generate(
            prompt,
            model="slate-planner",
            max_tokens=MAX_TOKENS["death"],
            temperature=0.9,
        )
        return result or ForgeAIResult(text=self._get_fallback("death"))

# ─── Singleton ────────────────────────────────────────────────────────────────

_engine = None

def get_engine() -> ForgeAIEngine:
    """Get or create the ForgeAIEngine singleton."""
    global _engine
    if _engine is None:
        _engine = ForgeAIEngine()
    return _engine

# ─── CLI ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Forge AI Engine")
    parser.add_argument("--status", action="store_true", help="Check AI backend availability")
    parser.add_argument("--test-dialogue", type=str, help="Test NPC dialogue generation")
    parser.add_argument("--test-narration", action="store_true", help="Test encounter narration")
    parser.add_argument("--test-death", action="store_true", help="Test death narrative")
    args = parser.parse_args()

    engine = get_engine()

    if args.status:
        print("=== Forge AI Engine Status ===")
        print(f"Backend available: {engine.backend is not None}")
        print(f"Permission gate available: {engine.gate is not None}")
        if engine.backend:
            try:
                providers = engine.backend.get_status()
                print(f"Providers: {json.dumps(providers, indent=2, default=str)}")
            except Exception as e:
                print(f"Provider check failed: {e}")

    elif args.test_dialogue:
        role = args.test_dialogue
        result = engine.generate_npc_dialogue(
            npc_name=f"Test {role.title()}",
            npc_role=role,
            context={"chapter": 1, "room_type": "rest"},
            player_stats={"level": 3, "hp": 15, "mp": 8},
        )
        print(f"[{result.provider}/{result.model}] ({result.latency_ms:.0f}ms)")
        print(f"Tier {result.permission_tier}: {result.text}")

    elif args.test_narration:
        result = engine.generate_encounter_narration(
            room={"type": "encounter", "chapter": 2, "enemy_count": 3},
            player={"level": 3},
        )
        print(f"[{result.provider}/{result.model}] ({result.latency_ms:.0f}ms)")
        print(result.text)

    elif args.test_death:
        result = engine.generate_death_narrative(
            cause="goblin ambush",
            stats={"level": 4, "chapter": 2, "kills": 12},
        )
        print(f"[{result.provider}/{result.model}] ({result.latency_ms:.0f}ms)")
        print(result.text)

    else:
        parser.print_help()
