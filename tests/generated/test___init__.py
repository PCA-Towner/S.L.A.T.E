import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(WORKSPACE_ROOT))

import pytest  # noqa: E402
from slate_web.components import (  # noqa: E402
    DevCycleRingGenerator,
    LearningPanelGenerator,
    FeedbackStreamGenerator,
    DiscordBotWidget,
    AgenticBehaviorWidget,
)
from slate_web.components import __all__ as _components_all  # noqa: E402

def test_imports():
    """Test if all components can be imported."""
    assert "DevCycleRingGenerator" in _components_all
    assert "LearningPanelGenerator" in _components_all
    assert "FeedbackStreamGenerator" in _components_all
    assert "DiscordBotWidget" in _components_all
    assert "AgenticBehaviorWidget" in _components_all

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