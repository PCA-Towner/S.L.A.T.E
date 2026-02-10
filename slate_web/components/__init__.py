#!/usr/bin/env python3
"""SLATE Web UI Components - Reusable dashboard components."""

from slate_web.components.dev_cycle_ring import DevCycleRingGenerator
from slate_web.components.learning_panel import LearningPanelGenerator
from slate_web.components.feedback_stream import FeedbackStreamGenerator
from slate_web.components.discord_bot_widget import DiscordBotWidget
from slate_web.components.agentic_behaviors import AgenticBehaviorWidget

__all__ = [
    "DevCycleRingGenerator",
    "LearningPanelGenerator",
    "FeedbackStreamGenerator",
    "DiscordBotWidget",
    "AgenticBehaviorWidget",
]
