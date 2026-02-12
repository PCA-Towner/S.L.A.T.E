# test_discord_workflows.py

import pytest
from slate.discord_workflows import StepResult, WorkflowResult, WorkflowEngine

@pytest.fixture
def step_result():
    return StepResult(success=True, data="Test Data")

@pytest.fixture
def workflow_result(step_result):
    return WorkflowResult(
        workflow_name="Test Workflow",
        success=True,
        steps_completed=1,
        total_steps=2,
        results=[step_result]
    )

def test_step_result_init():
    sr = StepResult(success=True, data="Test Data")
    assert sr.success is True
    assert sr.data == "Test Data"
    assert sr.error == ""
    assert sr.duration_ms == 0

def test_workflow_result_init(workflow_result):
    wr = workflow_result
    assert wr.workflow_name == "Test Workflow"
    assert wr.success is True
    assert wr.steps_completed == 1
    assert wr.total_steps == 2
    assert len(wr.results) == 1
    assert wr.duration_ms == 0
    assert wr.summary == ""

def test_workflow_engine_render_progress(monkeypatch, workflow_result):
    we = WorkflowEngine(None, None, None)
    steps = ["Step 1", "Step 2"]
    current_step = 0

    def mock_send(message):
        pass

    monkeypatch.setattr(we.bot, 'send', mock_send)

    we._render_progress("Test Workflow", steps, current_step, workflow_result.results)
    assert we.bot.send.call_count == 1