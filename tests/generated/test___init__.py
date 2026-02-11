import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(WORKSPACE_ROOT))

import pytest
from slate_web.components import (
    DevCycleRingGenerator,
    LearningPanelGenerator,
    FeedbackStreamGenerator,
    DiscordBotWidget,
    AgenticBehaviorWidget,
)

def test_imports():
    """Test if all components can be imported."""
    assert "DevCycleRingGenerator" in __all__
    assert "LearningPanelGenerator" in __all__
    assert "FeedbackStreamGenerator" in __all__
    assert "DiscordBotWidget" in __all__
    assert "AgenticBehaviorWidget" in __all__

def test_dev_cycle_ring_generator():
    """Test DevCycleRingGenerator class."""
    generator = DevCycleRingGenerator()
    assert isinstance(generator, DevCycleRingGenerator)

def test_learning_panel_generator():
    """Test LearningPanelGenerator class."""
    generator = LearningPanelGenerator()
    assert isinstance(generator, LearningPanelGenerator)

def test_agentic_behavior_widget():
    """Test AgenticBehaviorWidget class."""
    widget = AgenticBehaviorWidget()
    assert isinstance(widget, AgenticBehaviorWidget)