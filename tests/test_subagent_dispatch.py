# tests/test_subagent_dispatch.py

import pytest
import json
from slate.subagent_dispatch import (
    dispatch_to_model,
    analyze_tasks,
    classify_task,
    generate_code,
)

def test_dispatch_to_model():
    model = "test_model"
    prompt = "Test prompt"
    response = dispatch_to_model(model, prompt)
    assert response["model"] == model
    assert isinstance(response["response"], str)
    assert isinstance(response["elapsed_s"], float)
    assert isinstance(response["tokens"], int)
    assert isinstance(response["pure_tok_per_s"], float)

def test_analyze_tasks():
    tasks_path = "tests/test_data/current_tasks.json"
    with open(tasks_path, "w", encoding="utf-8") as f:
        json.dump({"tasks": ["task1", "task2"]}, f)
    result = analyze_tasks()
    assert isinstance(result, dict)
    assert "tasks" in result
    assert len(result["tasks"]) == 2

def test_classify_task():
    task_description = "Write a health check function"
    result = classify_task(task_description)
    assert isinstance(result, dict)
    assert result["response"] in ["code", "test", "plan", "docs", "fix", "deploy"]
    assert isinstance(result["elapsed_s"], float)

def test_generate_code():
    code_prompt = "Write a health check function"
    result = generate_code(code_prompt)
    assert isinstance(result, dict)
    assert isinstance(result["response"], str)
    assert isinstance(result["tokens"], int)
    assert isinstance(result["elapsed_s"], float)
    assert isinstance(result["pure_tok_per_s"], float)

if __name__ == "__main__":
    pytest.main(["-v", "tests/test_subagent_dispatch.py"])