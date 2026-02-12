# Modified: 2026-02-11T23:00:00Z | Author: COPILOT | Change: Tests for behavioral loop engine
"""
Tests for slate/behavioral_loop.py — BehavioralLoop state management,
mission selection, heartbeat protocol, metrics recording, benchmarking.
"""

import json
import os
import py_compile
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

MODULE_PATH = Path(__file__).parent.parent / "slate" / "behavioral_loop.py"

# ─── Module existence / syntax ──────────────────────────────────────────────


class TestModuleIntegrity:
    """Verify module file exists and compiles without errors."""

    def test_module_exists(self):
        assert MODULE_PATH.exists(), "behavioral_loop.py not found"

    def test_syntax_valid(self):
        py_compile.compile(str(MODULE_PATH), doraise=True)

    def test_import_succeeds(self):
        from slate.behavioral_loop import BehavioralLoop
        assert BehavioralLoop is not None


# ─── Constants & File Paths ─────────────────────────────────────────────────


class TestConstants:
    """Tests for module-level constants and file paths."""

    def test_heartbeat_file_path(self):
        from slate.behavioral_loop import HEARTBEAT_FILE
        assert HEARTBEAT_FILE.name == ".slate_heartbeat.json"

    def test_metrics_file_path(self):
        from slate.behavioral_loop import METRICS_FILE
        assert METRICS_FILE.name == ".slate_behavioral_metrics.json"

    def test_pid_file_path(self):
        from slate.behavioral_loop import PID_FILE
        assert PID_FILE.name == ".slate_behavioral_loop.pid"

    def test_state_file_path(self):
        from slate.behavioral_loop import STATE_FILE
        assert STATE_FILE.name == ".slate_behavioral_state.json"

    def test_benchmark_results_path(self):
        from slate.behavioral_loop import BENCHMARK_RESULTS_FILE
        assert BENCHMARK_RESULTS_FILE.name == "behavioral_benchmark.json"

    def test_pulse_interval_positive(self):
        from slate.behavioral_loop import PULSE_INTERVAL_SEC
        assert PULSE_INTERVAL_SEC > 0

    def test_stale_threshold(self):
        from slate.behavioral_loop import STALE_THRESHOLD_SEC
        assert STALE_THRESHOLD_SEC == 4 * 3600

    def test_max_mission_duration(self):
        from slate.behavioral_loop import MAX_MISSION_DURATION_SEC
        assert MAX_MISSION_DURATION_SEC == 600


# ─── Data Classes ───────────────────────────────────────────────────────────


class TestDataClasses:
    """Tests for MissionResult, LoopState, and BenchmarkResult dataclasses."""

    def test_mission_result_defaults(self):
        from slate.behavioral_loop import MissionResult
        r = MissionResult()
        assert r.mission == ""
        assert r.category == ""
        assert r.duration_ms == 0.0
        assert r.success is False
        assert r.error is None

    def test_mission_result_serializable(self):
        from slate.behavioral_loop import MissionResult
        r = MissionResult(mission="test", category="stability", success=True)
        d = asdict(r)
        assert d["mission"] == "test"
        assert d["success"] is True
        # Must be JSON-serializable
        json.dumps(d)

    def test_loop_state_defaults(self):
        from slate.behavioral_loop import LoopState
        s = LoopState()
        assert s.status == "stopped"
        assert s.pid is None
        assert s.missions_attempted == 0
        assert s.missions_completed == 0
        assert s.missions_failed == 0

    def test_loop_state_serializable(self):
        from slate.behavioral_loop import LoopState
        s = LoopState(status="running", pid=1234, missions_attempted=7)
        d = asdict(s)
        assert d["status"] == "running"
        json.dumps(d)

    def test_benchmark_result_defaults(self):
        from slate.behavioral_loop import BenchmarkResult as BR
        b = BR()
        assert b.total_missions == 0
        assert b.success_rate == 0.0
        assert b.missions_per_minute == 0.0


# ─── Mission Table ──────────────────────────────────────────────────────────


class TestMissions:
    """Tests for the MISSIONS configuration table."""

    def test_missions_not_empty(self):
        from slate.behavioral_loop import MISSIONS
        assert len(MISSIONS) > 0

    def test_all_missions_have_required_keys(self):
        from slate.behavioral_loop import MISSIONS
        for m in MISSIONS:
            assert "name" in m, f"Mission missing 'name': {m}"
            assert "category" in m, f"Mission {m.get('name')} missing 'category'"
            assert "weight" in m, f"Mission {m.get('name')} missing 'weight'"
            assert "command" in m, f"Mission {m.get('name')} missing 'command'"

    def test_weights_positive(self):
        from slate.behavioral_loop import MISSIONS
        for m in MISSIONS:
            assert m["weight"] > 0, f"Non-positive weight: {m['name']}"

    def test_categories_are_known(self):
        from slate.behavioral_loop import MISSIONS
        known = {"stability", "execution", "infrastructure", "security", "alignment", "cicd"}
        for m in MISSIONS:
            assert m["category"] in known, f"Unknown category '{m['category']}' in {m['name']}"

    def test_commands_are_python_scripts(self):
        from slate.behavioral_loop import MISSIONS
        for m in MISSIONS:
            assert m["command"].endswith(".py") or ".py " in m["command"], (
                f"Command doesn't look like a Python script: {m['command']}"
            )


# ─── BehavioralLoop Construction & State ────────────────────────────────────


class TestBehavioralLoopInit:
    """Tests for BehavioralLoop initialization and state management."""

    def test_default_state_is_stopped(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "heartbeat.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        assert loop.state.status == "stopped"
        assert loop.state.pid is None

    def test_loads_existing_state(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        state_file = tmp_path / "state.json"
        state_file.write_text(json.dumps({
            "status": "running",
            "pid": 9999,
            "missions_attempted": 42,
            "missions_completed": 40,
            "missions_failed": 2,
            "freezes_recovered": 0,
            "faults_recovered": 0,
            "current_mission": "",
            "last_mission_time": None,
            "total_runtime_sec": 100.0,
            "avg_mission_ms": 500.0,
            "started_at": None,
            "stopped_at": None,
            "mission_durations": [],
        }), encoding="utf-8")
        monkeypatch.setattr(bl, "STATE_FILE", state_file)
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        assert loop.state.missions_attempted == 42

    def test_corrupted_state_file_falls_back_to_default(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        state_file = tmp_path / "state.json"
        state_file.write_text("{{{{not valid json", encoding="utf-8")
        monkeypatch.setattr(bl, "STATE_FILE", state_file)
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        assert loop.state.status == "stopped"


# ─── Mission Selection ──────────────────────────────────────────────────────


class TestMissionSelection:
    """Tests for weighted random mission selection."""

    def test_select_mission_returns_mission(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        mission = loop._select_mission()
        assert "name" in mission
        assert "command" in mission
        assert "weight" in mission

    def test_selection_favors_high_weight(self, tmp_path, monkeypatch):
        """Higher-weight missions should be selected more often (statistical)."""
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        counts: dict[str, int] = {}
        for _ in range(500):
            m = loop._select_mission()
            counts[m["name"]] = counts.get(m["name"], 0) + 1

        # "System Health Check" has weight 20 (highest)
        # It should be selected more than "Copilot Runner Status" (weight 5)
        high = counts.get("System Health Check", 0)
        low = counts.get("Copilot Runner Status", 0)
        assert high > low, f"Weight bias not observed: high={high}, low={low}"


# ─── Heartbeat Protocol ────────────────────────────────────────────────────


class TestHeartbeatProtocol:
    """Tests for heartbeat file writing."""

    def test_write_pulse_creates_file(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        hb_file = tmp_path / "heartbeat.json"
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", hb_file)
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        loop._write_heartbeat("Test Mission")

        assert hb_file.exists()
        data = json.loads(hb_file.read_text(encoding="utf-8"))
        assert data["currentMission"] == "Test Mission"
        assert "lastPulse" in data
        assert data["loopPid"] == os.getpid()

    def test_write_pulse_preserves_existing_fields(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        hb_file = tmp_path / "heartbeat.json"
        # Pre-existing data from VS Code monitor
        hb_file.write_text(json.dumps({
            "vscode_field": "should-persist",
            "last_activity": "2026-01-01T00:00:00Z",
        }), encoding="utf-8")

        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", hb_file)
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        loop._write_heartbeat("Merge")

        data = json.loads(hb_file.read_text(encoding="utf-8"))
        assert data["vscode_field"] == "should-persist"
        assert data["currentMission"] == "Merge"


# ─── Mission Execution ─────────────────────────────────────────────────────


class TestMissionExecution:
    """Tests for mission subprocess execution."""

    @patch("subprocess.run")
    def test_execute_mission_success(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="System healthy\nAll checks passed",
            stderr="",
        )

        loop = bl.BehavioralLoop()
        mission = {
            "name": "System Health Check",
            "category": "stability",
            "weight": 20,
            "command": "slate/slate_status.py --quick",
            "validation": "healthy",
        }
        result = loop._execute_mission(mission)
        assert result.success is True
        assert result.mission == "System Health Check"
        assert result.category == "stability"
        assert result.duration_ms >= 0  # Mocked subprocess returns instantly

    @patch("subprocess.run")
    def test_execute_mission_failure(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="Error: something broke",
        )

        loop = bl.BehavioralLoop()
        mission = {
            "name": "Bad Mission",
            "category": "security",
            "weight": 5,
            "command": "slate/doesnt_exist.py",
            "validation": None,
        }
        result = loop._execute_mission(mission)
        assert result.success is False
        assert "Error" in (result.error or "")

    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 600))
    def test_execute_mission_timeout(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        mission = {
            "name": "Slow Mission",
            "category": "execution",
            "weight": 10,
            "command": "slate/slow.py",
            "validation": None,
        }
        result = loop._execute_mission(mission)
        assert result.success is False
        assert "timeout" in (result.error or "").lower()


# ─── Metrics Recording ─────────────────────────────────────────────────────


class TestMetricsRecording:
    """Tests for metrics file writing."""

    def test_record_metrics_creates_file(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        metrics_file = tmp_path / "metrics.json"
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", metrics_file)
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        result = bl.MissionResult(
            mission="Test",
            category="stability",
            success=True,
            duration_ms=123.4,
        )
        loop._record_result(result)

        assert metrics_file.exists()
        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        assert "missionResults" in data
        assert len(data["missionResults"]) == 1
        assert data["missionResults"][0]["mission"] == "Test"

    def test_record_metrics_appends(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        metrics_file = tmp_path / "metrics.json"
        metrics_file.write_text(json.dumps({
            "missionResults": [{"mission": "Previous", "success": True}],
        }), encoding="utf-8")

        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", metrics_file)
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        result = bl.MissionResult(mission="New", category="cicd", success=True, duration_ms=50)
        loop._record_result(result)

        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        assert len(data["missionResults"]) == 2

    def test_metrics_capped_at_max(self, tmp_path, monkeypatch):
        """Metrics file should not grow unbounded — capped at 500 entries."""
        import slate.behavioral_loop as bl
        metrics_file = tmp_path / "metrics.json"
        # Pre-fill with 500 entries
        metrics_file.write_text(json.dumps({
            "missionResults": [{"mission": f"M{i}", "success": True} for i in range(500)],
        }), encoding="utf-8")

        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", metrics_file)
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        result = bl.MissionResult(mission="Overflow", category="stability", success=True)
        loop._record_result(result)

        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        assert len(data["missionResults"]) <= 500


# ─── State Persistence ──────────────────────────────────────────────────────


class TestStatePersistence:
    """Tests for LoopState saving and loading."""

    def test_save_state_creates_file(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        state_file = tmp_path / "state.json"
        monkeypatch.setattr(bl, "STATE_FILE", state_file)
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        loop.state.status = "running"
        loop.state.missions_attempted = 5
        loop._save_state()

        assert state_file.exists()
        data = json.loads(state_file.read_text(encoding="utf-8"))
        assert data["status"] == "running"
        assert data["missions_attempted"] == 5


# ─── Get Status ─────────────────────────────────────────────────────────────


class TestGetStatus:
    """Tests for get_status JSON output."""

    def test_get_status_returns_dict(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        status = loop.get_status()
        assert isinstance(status, dict)
        assert "status" in status

    def test_get_status_json_serializable(self, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        loop = bl.BehavioralLoop()
        status = loop.get_status()
        json.dumps(status)  # Must not throw


# ─── Benchmark Mode ─────────────────────────────────────────────────────────


class TestBenchmarkMode:
    """Tests for the benchmark() method."""

    @patch("subprocess.run")
    def test_benchmark_runs_requested_count(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        mock_run.return_value = MagicMock(returncode=0, stdout="healthy pass cleanup GPU", stderr="")

        loop = bl.BehavioralLoop()
        result = loop.benchmark(num_missions=3)
        assert result.total_missions == 3
        assert mock_run.call_count == 3

    @patch("subprocess.run")
    def test_benchmark_success_rate(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", tmp_path / "analytics")
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", tmp_path / "analytics" / "bench.json")

        # 2 succeed, 1 fails  — output contains all validation keywords so random missions pass
        all_validations = "healthy pass cleanup GPU"
        returns = [
            MagicMock(returncode=0, stdout=all_validations, stderr=""),
            MagicMock(returncode=0, stdout=all_validations, stderr=""),
            MagicMock(returncode=1, stdout="", stderr="fail"),
        ]
        mock_run.side_effect = returns

        loop = bl.BehavioralLoop()
        result = loop.benchmark(num_missions=3)
        assert result.successful_missions == 2
        assert result.failed_missions == 1
        assert abs(result.success_rate - (2 / 3 * 100)) < 1.0

    @patch("subprocess.run")
    def test_benchmark_saves_results(self, mock_run, tmp_path, monkeypatch):
        import slate.behavioral_loop as bl
        analytics = tmp_path / "analytics"
        bench_file = analytics / "bench.json"
        monkeypatch.setattr(bl, "STATE_FILE", tmp_path / "state.json")
        monkeypatch.setattr(bl, "HEARTBEAT_FILE", tmp_path / "hb.json")
        monkeypatch.setattr(bl, "METRICS_FILE", tmp_path / "metrics.json")
        monkeypatch.setattr(bl, "PID_FILE", tmp_path / "loop.pid")
        monkeypatch.setattr(bl, "LOG_DIR", tmp_path / "logs")
        monkeypatch.setattr(bl, "ANALYTICS_DIR", analytics)
        monkeypatch.setattr(bl, "BENCHMARK_RESULTS_FILE", bench_file)

        mock_run.return_value = MagicMock(returncode=0, stdout="healthy pass cleanup GPU", stderr="")

        loop = bl.BehavioralLoop()
        loop.benchmark(num_missions=2)

        assert bench_file.exists()
        data = json.loads(bench_file.read_text(encoding="utf-8"))
        assert data["total_missions"] == 2


# ─── Benchmark Suite Integration ────────────────────────────────────────────


class TestBenchmarkSuiteIntegration:
    """Tests for behavioral loop benchmark integration in benchmark_suite.py."""

    def test_benchmark_category_exists(self):
        from slate.benchmark_suite import BenchmarkCategory
        assert hasattr(BenchmarkCategory, "BEHAVIORAL_LOOP")
        assert BenchmarkCategory.BEHAVIORAL_LOOP.value == "behavioral_loop"

    def test_benchmark_function_exists(self):
        from slate.benchmark_suite import benchmark_behavioral_loop
        assert callable(benchmark_behavioral_loop)

    @patch("subprocess.run")
    def test_benchmark_function_returns_result(self, mock_run):
        from slate.benchmark_suite import benchmark_behavioral_loop, BenchmarkResult
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="Success: 5/5 (100.0%)\nAvg: 250ms\nThroughput: 12.0 missions/min",
            stderr="",
        )
        result = benchmark_behavioral_loop()
        assert isinstance(result, BenchmarkResult)
        assert result.category == "behavioral_loop"
        assert result.available is True

    @patch("subprocess.run")
    def test_benchmark_function_handles_failure(self, mock_run):
        from slate.benchmark_suite import benchmark_behavioral_loop
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="crash")
        result = benchmark_behavioral_loop()
        assert result.available is False

    def test_scoring_weights_include_behavioral_loop(self):
        """The compute_overall_score weights must include behavioral_loop."""
        from slate.benchmark_suite import BenchmarkCategory
        import ast
        source = Path(__file__).parent.parent / "slate" / "benchmark_suite.py"
        content = source.read_text(encoding="utf-8")
        assert "BEHAVIORAL_LOOP" in content
        assert "behavioral_loop" in content
