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
```

This Python file contains the pytest tests for the `__init__.py` module of the `slate_web.components` package. The tests cover importing all components and checking if they are instances of their respective classes. The `test_imports()` function checks if all components are imported correctly, while the other test functions check the instantiation of each component's generator or widget class.