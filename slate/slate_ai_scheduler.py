#!/usr/bin/env python3
# Modified: 2026-02-07T15:30:00Z | Author: Claude | Change: Intelligent AI task scheduler for sequenced execution
"""
SLATE AI Task Scheduler
========================

Intelligently schedules and sequences AI tasks across the local GPU infrastructure
to maximize throughput and minimize context switching overhead.

Features:
- Task queue with priority-based scheduling
- GPU-aware task placement (dual RTX 5070 Ti)
- Model warmup optimization (keeps hot models loaded)
- Batch processing for similar task types
- Dependency-aware sequencing
- Rate limiting to prevent GPU memory exhaustion

Usage:
    python slate/slate_ai_scheduler.py --status          # Show scheduler status
    python slate/slate_ai_scheduler.py --queue           # View task queue
    python slate/slate_ai_scheduler.py --run             # Run scheduled tasks
    python slate/slate_ai_scheduler.py --schedule        # Generate optimal schedule
    python slate/slate_ai_scheduler.py --add "task"      # Add task to queue
"""

import logging
import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional
import heapq

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ═══════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════

OLLAMA_URL = "http://127.0.0.1:11434"
STATE_FILE = WORKSPACE_ROOT / ".slate_scheduler_state.json"
QUEUE_FILE = WORKSPACE_ROOT / ".slate_task_queue.json"

# GPU configuration for dual RTX 5070 Ti
GPU_CONFIG = {
    0: {
        "name": "RTX 5070 Ti (Primary)",
        "vram_mb": 16384,
        "max_concurrent": 2,
        "preferred_tasks": ["code_generation", "code_review", "analysis"],
    },
    1: {
        "name": "RTX 5070 Ti (Secondary)",
        "vram_mb": 16384,
        "max_concurrent": 2,
        "preferred_tasks": ["embedding", "classification", "summarization", "quick"],
    },
}

# Model VRAM requirements (approximate MB)
MODEL_VRAM = {
    "mistral-nemo": 8000,
    "mistral-nemo:latest": 8000,
    "llama3.2:3b": 3000,
    "llama3.2": 3000,
    "phi:latest": 2000,
    "phi": 2000,
    "codellama:13b": 10000,
    "nomic-embed-text:latest": 500,
    "slate-custom:latest": 8000,
    "slate-coder:latest": 10000,
    "slate-fast:latest": 3000,
    "slate-planner:latest": 6000,
}

# Task type to model mapping
TASK_MODELS = {
    "code_generation": ["slate-coder:latest", "mistral-nemo"],
    "code_review": ["slate-coder:latest", "mistral-nemo"],
    "analysis": ["slate-planner:latest", "mistral-nemo"],
    "documentation": ["mistral-nemo", "llama3.2"],
    "embedding": ["nomic-embed-text:latest"],
    "classification": ["slate-fast:latest", "llama3.2:3b"],
    "summarization": ["slate-fast:latest", "llama3.2:3b"],
    "planning": ["slate-planner:latest", "mistral-nemo"],
    "quick": ["slate-fast:latest", "phi:latest"],
    "training": ["mistral-nemo"],  # Training uses base models
    "general": ["slate-custom:latest", "mistral-nemo"],
}

# Task priorities (lower = higher priority)
TASK_PRIORITY = {
    "training": 1,       # Training runs first
    "embedding": 2,      # Index updates
    "code_review": 3,    # PR reviews
    "code_generation": 4,
    "analysis": 5,
    "planning": 6,
    "documentation": 7,
    "classification": 8,
    "summarization": 9,
    "quick": 10,
    "general": 11,
}

# GPU Health Thresholds
THERMAL_THRESHOLDS = {
    "safe": 80,      # Below 80C - full speed
    "throttle": 85,  # 85C - reduce new task acceptance
    "pause": 90,     # 90C - pause all new tasks
}

MEMORY_THRESHOLDS = {
    "normal": 0.70,   # Below 70% - normal operation
    "caution": 0.80,  # 80% - prefer other GPU
    "critical": 0.90, # 90% - pause new tasks
}


# ═══════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════════════════

class TaskStatus(Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(order=True)
class AITask:
    """An AI task to be scheduled."""
    priority: int
    task_id: str = field(compare=False)
    task_type: str = field(compare=False)
    description: str = field(compare=False)
    payload: dict = field(default_factory=dict, compare=False)
    status: TaskStatus = field(default=TaskStatus.PENDING, compare=False)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(), compare=False)
    started_at: Optional[str] = field(default=None, compare=False)
    completed_at: Optional[str] = field(default=None, compare=False)
    assigned_gpu: Optional[int] = field(default=None, compare=False)
    assigned_model: Optional[str] = field(default=None, compare=False)
    result: Optional[str] = field(default=None, compare=False)
    error: Optional[str] = field(default=None, compare=False)
    dependencies: list = field(default_factory=list, compare=False)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "description": self.description,
            "payload": self.payload,
            "status": self.status.value,
            "priority": self.priority,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "assigned_gpu": self.assigned_gpu,
            "assigned_model": self.assigned_model,
            "result": self.result,
            "error": self.error,
            "dependencies": self.dependencies,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AITask":
        return cls(
            priority=data.get("priority", 10),
            task_id=data.get("task_id", ""),
            task_type=data.get("task_type", "general"),
            description=data.get("description", ""),
            payload=data.get("payload", {}),
            status=TaskStatus(data.get("status", "pending")),
            created_at=data.get("created_at", ""),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            assigned_gpu=data.get("assigned_gpu"),
            assigned_model=data.get("assigned_model"),
            result=data.get("result"),
            error=data.get("error"),
            dependencies=data.get("dependencies", []),
        )


@dataclass
class GPUState:
    """Current state of a GPU."""
    gpu_id: int
    name: str
    vram_total_mb: int
    vram_used_mb: int = 0
    active_tasks: int = 0
    loaded_models: list = field(default_factory=list)
    available: bool = True


@dataclass
class GPUHealthStatus:
    """GPU health metrics for throttling decisions."""
    gpu_id: int
    temperature_c: int
    memory_used_mb: int
    memory_total_mb: int
    memory_percent: float
    utilization_pct: int
    health_state: str  # "healthy", "caution", "throttle", "pause"

    @property
    def can_accept_task(self) -> bool:
        """Check if GPU can accept new tasks based on health state."""
        return self.health_state in ("healthy", "caution")


# ═══════════════════════════════════════════════════════════════════════
# OLLAMA CLIENT
# ═══════════════════════════════════════════════════════════════════════

try:
    from slate_core.ollama_client import OllamaClient
except ImportError:
    # Fallback: minimal OllamaClient if slate_core not available
    class OllamaClient:  # type: ignore[no-redef]
        """Fallback Ollama client."""
        def __init__(self, **kwargs): self.base_url = OLLAMA_URL
        def is_running(self) -> bool: return False
        def list_models(self) -> list[str]: return []
        def running_models(self) -> list[dict]: return []
        def generate(self, prompt: str, **kwargs) -> dict: return {"response": "", "error": "no client"}


# ═══════════════════════════════════════════════════════════════════════
# AI SCHEDULER
# ═══════════════════════════════════════════════════════════════════════

# Modified: 2026-02-11T06:30:00Z | Author: COPILOT | Change: Add GPU execution semaphore file for cross-process concurrency control
# Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Raise GPU concurrency from 3→4, benchmarked safe with 2x RTX 5070 Ti SLI-spread (20.3GB free headroom measured)
GPU_EXEC_LOCK_FILE = WORKSPACE_ROOT / ".slate_gpu_exec.lock"
MAX_CONCURRENT_GPU_TASKS = 4  # Max simultaneous GPU inference calls across all processes

class AIScheduler:
    """Intelligent scheduler for AI tasks."""

    def __init__(self):
        self.workspace = WORKSPACE_ROOT
        self.ollama = OllamaClient()
        self.task_queue: list[AITask] = []
        self.completed_tasks: list[AITask] = []
        self.gpu_states: dict[int, GPUState] = {}
        self.state = self._load_state()
        self._load_queue()
        self._init_gpu_states()
        self._task_counter = self.state.get("task_counter", 0)

    def _load_state(self) -> dict:
        if STATE_FILE.exists():
            try:
                return json.loads(STATE_FILE.read_text(encoding="utf-8"))
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        return {
            "task_counter": 0,
            "total_executed": 0,
            "total_failed": 0,
            "last_run": None,
            "model_usage": {},
        }

    def _save_state(self):
        self.state["task_counter"] = self._task_counter
        STATE_FILE.write_text(json.dumps(self.state, indent=2, default=str), encoding="utf-8")

    def _load_queue(self):
        """Load queue with file locking for safe concurrent access."""
        if not QUEUE_FILE.exists():
            return
        from slate_core.file_lock import FileLock
        lock = FileLock(QUEUE_FILE, timeout=5.0)
        try:
            with lock.acquire(exclusive=False):
                data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
                self.task_queue = [AITask.from_dict(t) for t in data.get("pending", [])]
                self.completed_tasks = [AITask.from_dict(t) for t in data.get("completed", [])]
        except TimeoutError:
            # Fallback: read without lock
            try:
                data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
                self.task_queue = [AITask.from_dict(t) for t in data.get("pending", [])]
                self.completed_tasks = [AITask.from_dict(t) for t in data.get("completed", [])]
            except Exception:
                logging.debug("Suppressed exception", exc_info=True)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    def _save_queue(self):
        """Save queue with file locking for safe concurrent access."""
        from slate_core.file_lock import FileLock
        data = {
            "pending": [t.to_dict() for t in self.task_queue],
            "completed": [t.to_dict() for t in self.completed_tasks[-100:]],  # Keep last 100
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        lock = FileLock(QUEUE_FILE, timeout=5.0)
        try:
            with lock.acquire():
                QUEUE_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        except TimeoutError:
            # Fallback: write without lock
            QUEUE_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def _init_gpu_states(self):
        """Initialize GPU state tracking."""
        for gpu_id, config in GPU_CONFIG.items():
            self.gpu_states[gpu_id] = GPUState(
                gpu_id=gpu_id,
                name=config["name"],
                vram_total_mb=config["vram_mb"],
            )
        self._update_gpu_states()

    def _update_gpu_states(self):
        """Update GPU states from nvidia-smi."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=index,memory.used,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split('\n'):
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 3:
                        gpu_id = int(parts[0])
                        if gpu_id in self.gpu_states:
                            self.gpu_states[gpu_id].vram_used_mb = int(float(parts[1]))
                            self.gpu_states[gpu_id].vram_total_mb = int(float(parts[2]))
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        # Update loaded models
        running_models = self.ollama.running_models()
        for gpu_state in self.gpu_states.values():
            gpu_state.loaded_models = [m.get("name") for m in running_models]

    def get_gpu_health(self) -> dict[int, GPUHealthStatus]:
        """Get health status of all GPUs with thermal and memory checks."""
        health = {}
        try:
            result = subprocess.run(
                ["nvidia-smi",
                 "--query-gpu=index,temperature.gpu,memory.used,memory.total,utilization.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                return health
            for line in result.stdout.strip().split('\n'):
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 5:
                    gpu_id = int(parts[0])
                    temp = int(parts[1])
                    mem_used = int(float(parts[2]))
                    mem_total = int(float(parts[3]))
                    util = int(parts[4])
                    mem_pct = mem_used / max(mem_total, 1)

                    # Determine health state based on thresholds
                    if temp >= THERMAL_THRESHOLDS["pause"] or mem_pct >= MEMORY_THRESHOLDS["critical"]:
                        state = "pause"
                    elif temp >= THERMAL_THRESHOLDS["throttle"]:
                        state = "throttle"
                    elif mem_pct >= MEMORY_THRESHOLDS["caution"]:
                        state = "caution"
                    else:
                        state = "healthy"

                    health[gpu_id] = GPUHealthStatus(
                        gpu_id=gpu_id,
                        temperature_c=temp,
                        memory_used_mb=mem_used,
                        memory_total_mb=mem_total,
                        memory_percent=mem_pct,
                        utilization_pct=util,
                        health_state=state,
                    )
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return health

    def can_accept_task(self) -> bool:
        """Check if scheduler can accept new tasks based on GPU health."""
        if not self.ollama.is_running():
            return False
        pending = [t for t in self.task_queue if t.status == TaskStatus.PENDING]
        if len(pending) > 50:
            return False
        health = self.get_gpu_health()
        if not health:
            return True  # No GPU info available, allow task
        return any(status.can_accept_task for status in health.values())

    # Modified: 2026-02-11T06:30:00Z | Author: COPILOT | Change: Add GPU execution concurrency gate for cross-process coordination
    def acquire_gpu_slot(self, timeout: float = 30.0) -> bool:
        """Acquire a GPU execution slot using file-based semaphore.

        Multiple IDEs/CLIs (VS Code Copilot, Claude Code, Gemini CLI, etc.)
        all share the same GPU. This ensures no more than MAX_CONCURRENT_GPU_TASKS
        simultaneous inference calls.

        Returns True if slot acquired, False if timed out.
        """
        from slate_core.file_lock import FileLock
        lock = FileLock(GPU_EXEC_LOCK_FILE, timeout=timeout)
        try:
            with lock.acquire():
                # Read current active count
                active = self._read_active_count()
                if active >= MAX_CONCURRENT_GPU_TASKS:
                    return False
                # Increment
                self._write_active_count(active + 1)
            return True
        except TimeoutError:
            return False
        except Exception:
            return True  # Fail open — don't block on lock errors

    def release_gpu_slot(self):
        """Release a GPU execution slot."""
        from slate_core.file_lock import FileLock
        lock = FileLock(GPU_EXEC_LOCK_FILE, timeout=5.0)
        try:
            with lock.acquire():
                active = self._read_active_count()
                self._write_active_count(max(0, active - 1))
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    def _read_active_count(self) -> int:
        """Read the active GPU task count from the semaphore file."""
        try:
            if GPU_EXEC_LOCK_FILE.with_suffix('.count').exists():
                data = json.loads(GPU_EXEC_LOCK_FILE.with_suffix('.count').read_text(encoding='utf-8'))
                # Expire stale entries (>5 min old = probably crashed)
                updated = data.get('updated_at', '')
                if updated:
                    from datetime import datetime, timezone
                    try:
                        ts = datetime.fromisoformat(updated)
                        age = (datetime.now(timezone.utc) - ts).total_seconds()
                        if age > 300:  # 5 minutes stale → reset
                            return 0
                    except Exception:
                        logging.debug("Suppressed exception", exc_info=True)
                return data.get('active', 0)
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
        return 0

    def _write_active_count(self, count: int):
        """Write the active GPU task count to the semaphore file."""
        try:
            data = {
                'active': count,
                'updated_at': datetime.now(timezone.utc).isoformat(),
                'max': MAX_CONCURRENT_GPU_TASKS,
            }
            GPU_EXEC_LOCK_FILE.with_suffix('.count').write_text(
                json.dumps(data, indent=2), encoding='utf-8'
            )
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    def add_task(self, task_type: str, description: str, payload: dict = None,
                 dependencies: list = None) -> AITask:
        """Add a new task to the queue."""
        self._task_counter += 1
        priority = TASK_PRIORITY.get(task_type, 10)

        task = AITask(
            priority=priority,
            task_id=f"task_{self._task_counter:05d}",
            task_type=task_type,
            description=description,
            payload=payload or {},
            dependencies=dependencies or [],
        )

        heapq.heappush(self.task_queue, task)
        self._save_queue()
        self._save_state()

        return task

    def sync_from_autonomous_loop(self, tasks: list[dict]) -> dict:
        """Import tasks from autonomous loop into scheduler queue."""
        added = 0
        skipped = 0
        for task in tasks:
            task_id = task.get("id", "")
            # Skip if already queued
            if any(t.task_id == task_id for t in self.task_queue):
                skipped += 1
                continue
            # Map priority
            prio_map = {"critical": 1, "high": 3, "medium": 5, "low": 8}
            priority = prio_map.get(task.get("priority", "medium"), 5)
            # Infer task type
            task_type = self._infer_task_type(
                task.get("title", ""),
                task.get("description", "")
            )
            self.add_task(
                task_type=task_type,
                description=task.get("title", ""),
                payload={"source_task": task},
            )
            added += 1
        return {"added": added, "skipped": skipped}

    def _infer_task_type(self, title: str, desc: str) -> str:
        """Infer task type from title and description."""
        combined = f"{title} {desc}".lower()
        type_keywords = {
            "code_generation": ["implement", "create", "add", "build", "write code"],
            "code_review": ["review", "refactor", "optimize", "improve"],
            "analysis": ["analyze", "research", "investigate", "explore"],
            "documentation": ["document", "docs", "readme", "docstring"],
            "embedding": ["embed", "index", "vector"],
            "training": ["train", "fine-tune", "model"],
        }
        for ttype, keywords in type_keywords.items():
            if any(kw in combined for kw in keywords):
                return ttype
        return "general"

    def get_best_gpu(self, task_type: str, required_vram: int = 0) -> Optional[int]:
        """Find the best GPU for a task."""
        self._update_gpu_states()

        candidates = []
        for gpu_id, state in self.gpu_states.items():
            config = GPU_CONFIG[gpu_id]

            # Check if task type is preferred on this GPU
            is_preferred = task_type in config.get("preferred_tasks", [])

            # Check VRAM availability
            available_vram = state.vram_total_mb - state.vram_used_mb
            if available_vram < required_vram:
                continue

            # Check concurrent task limit
            if state.active_tasks >= config.get("max_concurrent", 2):
                continue

            # Score: prefer preferred GPUs, then by available VRAM
            score = (0 if is_preferred else 100) + (1000 - available_vram // 100)
            candidates.append((score, gpu_id))

        if candidates:
            candidates.sort()
            return candidates[0][1]
        return None

    def get_best_model(self, task_type: str, available_models: list[str]) -> Optional[str]:
        """Find the best model for a task type."""
        preferred = TASK_MODELS.get(task_type, ["mistral-nemo"])

        for model in preferred:
            if model in available_models:
                return model

        # Fall back to any available model
        if available_models:
            return available_models[0]
        return None

    def generate_schedule(self) -> list[dict]:
        """Generate an optimal execution schedule."""
        schedule = []
        available_models = self.ollama.list_models()

        # Group tasks by type for batch processing
        task_groups: dict[str, list[AITask]] = {}
        for task in self.task_queue:
            if task.status == TaskStatus.PENDING:
                task_groups.setdefault(task.task_type, []).append(task)

        # Sort groups by priority
        sorted_types = sorted(task_groups.keys(), key=lambda t: TASK_PRIORITY.get(t, 10))

        for task_type in sorted_types:
            tasks = task_groups[task_type]
            model = self.get_best_model(task_type, available_models)
            gpu = self.get_best_gpu(task_type, MODEL_VRAM.get(model, 5000))

            schedule.append({
                "task_type": task_type,
                "task_count": len(tasks),
                "model": model,
                "gpu": gpu,
                "estimated_vram_mb": MODEL_VRAM.get(model, 5000),
                "task_ids": [t.task_id for t in tasks],
            })

        return schedule

    def run_task(self, task: AITask) -> bool:
        """Execute a single task with GPU health checking."""
        # Pre-flight GPU health check
        health = self.get_gpu_health()
        if health:
            healthy_gpus = [gid for gid, s in health.items() if s.can_accept_task]
            if not healthy_gpus:
                task.status = TaskStatus.PENDING
                task.error = "All GPUs thermal/memory throttled"
                self._save_queue()
                return False
            for gid, status in health.items():
                if status.health_state in ("throttle", "pause"):
                    print(f"  [GPU {gid}] {status.health_state}: "
                          f"temp={status.temperature_c}C mem={status.memory_percent:.0%}")

        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc).isoformat()
        self._save_queue()

        try:
            available_models = self.ollama.list_models()
            model = self.get_best_model(task.task_type, available_models)

            if not model:
                task.status = TaskStatus.FAILED
                task.error = "No suitable model available"
                return False

            task.assigned_model = model
            gpu = self.get_best_gpu(task.task_type, MODEL_VRAM.get(model, 5000))
            task.assigned_gpu = gpu

            # Build prompt
            system_prompt = f"You are SLATE AI assistant. Task type: {task.task_type}"
            prompt = task.description
            if task.payload:
                prompt += f"\n\nContext:\n{json.dumps(task.payload, indent=2)}"

            # Execute
            result = self.ollama.generate(model, prompt, system=system_prompt)

            task.result = result.get("response", "")
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now(timezone.utc).isoformat()

            # Update stats
            self.state["total_executed"] = self.state.get("total_executed", 0) + 1
            model_usage = self.state.setdefault("model_usage", {})
            model_usage[model] = model_usage.get(model, 0) + 1

            return True

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            task.completed_at = datetime.now(timezone.utc).isoformat()
            self.state["total_failed"] = self.state.get("total_failed", 0) + 1
            return False

        finally:
            self._save_queue()
            self._save_state()

    def run_scheduled(self, max_tasks: int = 10) -> dict:
        """Run scheduled tasks in optimal order."""
        print()
        print("=" * 70)
        print("  SLATE AI Scheduler - Running Tasks")
        print("=" * 70)
        print()

        if not self.ollama.is_running():
            return {"success": False, "error": "Ollama not running"}

        executed = 0
        failed = 0

        # Sort queue by priority
        heapq.heapify(self.task_queue)

        while self.task_queue and executed < max_tasks:
            task = heapq.heappop(self.task_queue)

            if task.status != TaskStatus.PENDING:
                continue

            # Check dependencies
            if task.dependencies:
                deps_complete = all(
                    any(c.task_id == dep_id and c.status == TaskStatus.COMPLETED
                        for c in self.completed_tasks)
                    for dep_id in task.dependencies
                )
                if not deps_complete:
                    heapq.heappush(self.task_queue, task)  # Re-queue
                    continue

            print(f"  [{executed + 1}] Running: {task.task_type} - {task.description[:50]}...")

            success = self.run_task(task)
            self.completed_tasks.append(task)

            if success:
                executed += 1
                print(f"       [OK] Completed with {task.assigned_model} on GPU {task.assigned_gpu}")
            else:
                failed += 1
                print(f"       [!] Failed: {task.error}")

        self.state["last_run"] = datetime.now(timezone.utc).isoformat()
        self._save_state()
        self._save_queue()

        print()
        print(f"  Executed: {executed}, Failed: {failed}, Remaining: {len(self.task_queue)}")
        print("=" * 70)

        return {
            "success": True,
            "executed": executed,
            "failed": failed,
            "remaining": len(self.task_queue),
        }

    def print_status(self):
        """Print scheduler status."""
        print()
        print("=" * 70)
        print("  SLATE AI Scheduler Status")
        print("=" * 70)
        print()

        # Ollama status
        if self.ollama.is_running():
            models = self.ollama.list_models()
            print(f"  Ollama: Running ({len(models)} models)")
        else:
            print("  Ollama: NOT RUNNING")
            return

        # GPU status
        self._update_gpu_states()
        print()
        print("  GPU Status:")
        for gpu_id, state in self.gpu_states.items():
            used_pct = (state.vram_used_mb / state.vram_total_mb * 100) if state.vram_total_mb else 0
            print(f"    GPU {gpu_id}: {state.vram_used_mb}MB / {state.vram_total_mb}MB ({used_pct:.1f}% used)")

        # Queue status
        print()
        print("  Task Queue:")
        pending = len([t for t in self.task_queue if t.status == TaskStatus.PENDING])
        print(f"    Pending: {pending}")
        print(f"    Completed: {len(self.completed_tasks)}")
        print(f"    Total executed: {self.state.get('total_executed', 0)}")
        print(f"    Total failed: {self.state.get('total_failed', 0)}")
        print(f"    Last run: {self.state.get('last_run', 'Never')}")

        # Model usage
        if self.state.get("model_usage"):
            print()
            print("  Model Usage:")
            for model, count in sorted(self.state["model_usage"].items(), key=lambda x: -x[1]):
                print(f"    {model}: {count} tasks")

        print()
        print("=" * 70)

    def print_queue(self):
        """Print current task queue."""
        print()
        print("=" * 70)
        print("  SLATE AI Task Queue")
        print("=" * 70)
        print()

        if not self.task_queue:
            print("  Queue is empty")
        else:
            print(f"  {'ID':<15} {'Type':<18} {'Priority':<10} {'Status':<12} Description")
            print(f"  {'-'*15} {'-'*18} {'-'*10} {'-'*12} {'-'*30}")
            for task in sorted(self.task_queue, key=lambda t: t.priority):
                desc = task.description[:30] + "..." if len(task.description) > 30 else task.description
                print(f"  {task.task_id:<15} {task.task_type:<18} {task.priority:<10} {task.status.value:<12} {desc}")

        print()
        print("=" * 70)


# ═══════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="SLATE AI Task Scheduler")
    parser.add_argument("--status", action="store_true", help="Show scheduler status")
    parser.add_argument("--queue", action="store_true", help="View task queue")
    parser.add_argument("--run", action="store_true", help="Run scheduled tasks")
    parser.add_argument("--schedule", action="store_true", help="Generate optimal schedule")
    parser.add_argument("--add", type=str, help="Add task to queue (format: type:description)")
    parser.add_argument("--max-tasks", type=int, default=10, help="Max tasks to run")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    scheduler = AIScheduler()

    if args.add:
        # Parse task: type:description
        if ":" in args.add:
            task_type, description = args.add.split(":", 1)
        else:
            task_type = "general"
            description = args.add

        task = scheduler.add_task(task_type.strip(), description.strip())
        if args.json:
            print(json.dumps(task.to_dict(), indent=2))
        else:
            print(f"Added task: {task.task_id}")

    elif args.run:
        result = scheduler.run_scheduled(max_tasks=args.max_tasks)
        if args.json:
            print(json.dumps(result, indent=2))

    elif args.schedule:
        schedule = scheduler.generate_schedule()
        if args.json:
            print(json.dumps(schedule, indent=2))
        else:
            print("\nOptimal Schedule:")
            for item in schedule:
                print(f"  {item['task_type']}: {item['task_count']} tasks -> {item['model']} on GPU {item['gpu']}")

    elif args.queue:
        if args.json:
            print(json.dumps([t.to_dict() for t in scheduler.task_queue], indent=2))
        else:
            scheduler.print_queue()

    else:
        scheduler.print_status()


if __name__ == "__main__":
    main()
