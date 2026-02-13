#!/usr/bin/env python3
# Modified: 2026-02-12T03:00:00Z | Author: COPILOT | Change: Copilot session dispatch helper — enables Copilot to delegate tasks to local Ollama subagents
"""
SLATE Copilot Dispatch Helper
===============================
Purpose: Called by GitHub Copilot (Claude Opus 4.6) via run_in_terminal to
dispatch subtasks to local Ollama models during interactive sessions.

This is NOT a general-purpose inference tool. It is specifically designed for
the Copilot agent to call via terminal commands, receive structured output,
and fold results back into its reasoning. All output is formatted for
machine consumption with clear delimiters.

Usage from Copilot:
    python slate/copilot_dispatch.py classify "Fix the broken GPU endpoint"
    python slate/copilot_dispatch.py plan "Add health check monitoring"
    python slate/copilot_dispatch.py code "Write a function to parse YAML config"
    python slate/copilot_dispatch.py review < file.py
    python slate/copilot_dispatch.py summarize "Long text here..."
    python slate/copilot_dispatch.py analyze-file slate/slate_status.py
    python slate/copilot_dispatch.py batch-classify "task1" "task2" "task3"
    python slate/copilot_dispatch.py chain "Implement error retry logic"
    python slate/copilot_dispatch.py multi code="Write X" plan="Break down Y"

Models:
    slate-fast (3B)     → classify, summarize, triage  (~308 tok/s, GPU 1)
    slate-planner (7B)  → plan, analyze, decompose     (~150 tok/s, GPU 0)
    slate-coder (12B)   → code, review, refactor       (~100 tok/s, GPU 0)

Cost: $0.00 (all local GPU inference)
"""

import json
import os
import sys
from pathlib import Path

# Ensure workspace is on sys.path
WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

if sys.platform == "win32":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]

from slate.subagent_router import SubagentRouter  # noqa: E402

def _print_header(cmd: str, model: str):
    """Print machine-readable header."""
    print(f"[SLATE-DISPATCH] cmd={cmd} model={model} cost=$0.00")
    print("---")

def _print_footer(stats: dict):
    """Print machine-readable footer with stats."""
    print("---")
    print(f"[SLATE-STATS] dispatches={stats['dispatches']} "
          f"tokens={stats['total_tokens']} "
          f"time={stats['total_time_s']:.1f}s "
          f"tok/s={stats['avg_tok_per_s']:.0f} "
          f"cost=$0.00")

def cmd_classify(router: SubagentRouter, args: list[str]):
    """Classify a task into: code/test/plan/docs/fix/deploy."""
    task = " ".join(args) if args else "No task provided"
    _print_header("classify", "slate-fast")
    category = router.classify(task)
    print(f"CATEGORY: {category}")
    _print_footer(router.session_stats())

def cmd_plan(router: SubagentRouter, args: list[str]):
    """Break a task into implementation steps."""
    task = " ".join(args) if args else "No task provided"
    _print_header("plan", "slate-planner")
    steps = router.plan(task, num_steps=5)
    for i, step in enumerate(steps, 1):
        print(f"{i}. {step}")
    _print_footer(router.session_stats())

def cmd_code(router: SubagentRouter, args: list[str]):
    """Generate code using slate-coder."""
    prompt = " ".join(args) if args else "No prompt provided"
    _print_header("code", "slate-coder")
    code = router.generate(prompt, max_tokens=800)
    print(code)
    _print_footer(router.session_stats())

def cmd_review(router: SubagentRouter, args: list[str]):
    """Review code from stdin or args."""
    if not sys.stdin.isatty():
        code = sys.stdin.read()
        context = " ".join(args) if args else ""
    else:
        code = " ".join(args) if args else "def foo(): pass"
        context = ""
    _print_header("review", "slate-coder")
    review = router.review(code, context=context)
    print(review)
    _print_footer(router.session_stats())

def cmd_summarize(router: SubagentRouter, args: list[str]):
    """Summarize text using slate-fast."""
    if not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        text = " ".join(args) if args else "No text provided"
    _print_header("summarize", "slate-fast")
    summary = router.summarize(text, max_sentences=3)
    print(summary)
    _print_footer(router.session_stats())

def cmd_analyze_file(router: SubagentRouter, args: list[str]):
    """Read a file and have slate-planner analyze its purpose/structure."""
    if not args:
        print("ERROR: Provide a file path")
        return
    filepath = args[0]
    if not os.path.isabs(filepath):
        filepath = os.path.join(WORKSPACE, filepath)

    if not os.path.exists(filepath):
        print(f"ERROR: File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # Truncate to ~3000 chars for context window
    if len(content) > 3000:
        content = content[:1500] + "\n\n... [TRUNCATED] ...\n\n" + content[-1500:]

    filename = os.path.basename(filepath)
    prompt = (
        f"Analyze this file '{filename}' and provide:\n"
        f"1. PURPOSE: What this file does (1 sentence)\n"
        f"2. KEY COMPONENTS: List main classes/functions (max 5)\n"
        f"3. STATUS: Is it active, deprecated, or needs work?\n"
        f"4. DEPENDENCIES: What it imports/requires\n\n"
        f"File content:\n{content}"
    )

    _print_header("analyze-file", "slate-planner")
    result = router._dispatch("slate-planner", prompt, max_tokens=400, temperature=0.3,
                               task_type="plan")
    print(result.response)
    _print_footer(router.session_stats())

def cmd_batch_classify(router: SubagentRouter, args: list[str]):
    """Classify multiple tasks in parallel."""
    if not args:
        print("ERROR: Provide task descriptions as separate arguments")
        return
    _print_header("batch-classify", "slate-fast")
    categories = router.batch_classify(args)
    for task, cat in zip(args, categories):
        print(f"  {cat:8s} | {task}")
    _print_footer(router.session_stats())

def cmd_chain(router: SubagentRouter, args: list[str]):
    """Full chain: classify → plan → generate (if coding task)."""
    task = " ".join(args) if args else "No task provided"
    _print_header("chain", "slate-fast → slate-planner → slate-coder")
    result = router.chain(task, parallel=True)
    print(f"CATEGORY: {result['category']}")
    print("STEPS:")
    for i, step in enumerate(result.get('steps', []), 1):
        print(f"  {i}. {step}")
    if result.get('code'):
        print("\nGENERATED CODE:")
        print(result['code'])
    _print_footer(router.session_stats())

def cmd_multi(router: SubagentRouter, args: list[str]):
    """Execute multiple dispatch types in one call.

    Format: type1="prompt1" type2="prompt2"
    Example: code="Write a parser" plan="Design auth flow"
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    # Parse type=prompt pairs
    tasks = {}
    for arg in args:
        if "=" in arg:
            task_type, prompt = arg.split("=", 1)
            task_type = task_type.strip().strip('"')
            prompt = prompt.strip().strip('"')
            tasks[task_type] = prompt

    if not tasks:
        print("ERROR: Use format type=\"prompt\", e.g. code=\"Write X\" plan=\"Break down Y\"")
        return

    _print_header("multi", f"{len(tasks)} parallel dispatches")

    dispatch_map = {
        "classify": lambda p: ("slate-fast", router.classify(p)),
        "plan": lambda p: ("slate-planner", "\n".join(f"{i+1}. {s}" for i, s in enumerate(router.plan(p)))),
        "code": lambda p: ("slate-coder", router.generate(p)),
        "review": lambda p: ("slate-coder", router.review(p)),
        "summarize": lambda p: ("slate-fast", router.summarize(p)),
    }

    results = {}
    with ThreadPoolExecutor(max_workers=min(len(tasks), 4)) as pool:
        futures = {}
        for task_type, prompt in tasks.items():
            fn = dispatch_map.get(task_type)
            if fn:
                futures[pool.submit(fn, prompt)] = task_type
            else:
                results[task_type] = f"ERROR: Unknown type '{task_type}'. Use: classify/plan/code/review/summarize"

        for fut in as_completed(futures):
            task_type = futures[fut]
            try:
                model, result = fut.result(timeout=120)
                results[task_type] = result
            except Exception as e:
                results[task_type] = f"ERROR: {e}"

    for task_type, result in results.items():
        print(f"\n=== {task_type.upper()} ===")
        print(result)

    _print_footer(router.session_stats())

def cmd_reduce(router: SubagentRouter, args: list[str]):
    """Compress verbose output through slate-fast for token savings."""
    if not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        text = " ".join(args) if args else "No text provided"

    task_type = "generic"
    # Check if first arg is a task type
    if args and args[0] in ("review", "plan", "code", "summarize", "generic"):
        task_type = args[0]
        text = " ".join(args[1:]) if len(args) > 1 else text

    _print_header("reduce", "slate-fast")
    reduction = router.reduce(text, task_type=task_type)
    print(f"ORIGINAL: {reduction.original_tokens} tokens")
    print(f"COMPRESSED: {reduction.compressed_tokens} tokens")
    print(f"SAVINGS: {reduction.savings_pct}% ({reduction.tokens_saved} tokens saved)")
    print(f"OVERHEAD: {reduction.overhead_ms:.0f}ms")
    if not reduction.skipped:
        print(f"\n{reduction.compressed}")
    else:
        print("\n(Output already short enough — no compression needed)")
    _print_footer(router.session_stats())

def cmd_status(router: SubagentRouter, args: list[str]):
    """Show dispatch stats and model availability."""
    _print_header("status", "none")

    # Session stats
    session = router.session_stats()
    print(f"Session: {session['dispatches']} dispatches, "
          f"{session['total_tokens']} tokens, "
          f"{session['total_time_s']:.1f}s")

    # Log stats
    log_stats = SubagentRouter.get_log_stats()
    print(f"\nAll-time: {log_stats['total_dispatches']} dispatches, "
          f"{log_stats['total_tokens']} tokens, "
          f"{log_stats['usable_training_pairs']} usable pairs "
          f"({log_stats.get('usable_ratio', 0)*100:.0f}%)")

    if log_stats.get("by_model"):
        print("\nBy model:")
        for model, data in log_stats["by_model"].items():
            avg_tok = round(data['tokens'] / data['time_s'], 1) if data['time_s'] > 0 else 0
            print(f"  {model:20s} {data['count']:4d} calls | "
                  f"{data['tokens']:6d} tokens | "
                  f"{avg_tok:.0f} tok/s")

    if log_stats.get("by_type"):
        print("\nBy task type:")
        for ttype, count in sorted(log_stats["by_type"].items(), key=lambda x: -x[1]):
            print(f"  {ttype:15s} {count:4d}")

    print("\nTotal cost: $0.00")

# Modified: 2026-02-12T22:45:00Z | Author: COPILOT | Change: Add breakthroughs command for empirical magic alert monitoring
def cmd_breakthroughs(router: SubagentRouter, args: list[str]):
    """Show discovered empirical magic breakthroughs and alerts."""
    _print_header("breakthroughs", "none")

    alert_file = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / ".slate_analytics" / "breakthrough_alerts.json"
    bt_log = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "data" / "breakthroughs.jsonl"

    if alert_file.exists():
        with open(alert_file, "r", encoding="utf-8") as f:
            alert = json.load(f)
        print(f"ALERT LEVEL: {alert.get('alert_level', 'NONE')}")
        print(f"BREAKTHROUGHS: {alert.get('count', 0)}")
        print(f"TIMESTAMP: {alert.get('timestamp', 'unknown')}")
        for bt in alert.get("breakthroughs", []):
            print(f"\n  [{bt['type'].upper()}] {bt['name']}")
            print(f"    {bt['description']}")
            print(f"    Metric: {bt.get('metric', 0):.1f}")
    else:
        print("No breakthroughs discovered yet.")
        print("Run: python slate/empirical_magic_benchmark.py --full")

    if bt_log.exists():
        count = sum(1 for line in open(bt_log, "r", encoding="utf-8") if line.strip())
        print(f"\nTotal historical breakthroughs: {count}")

    print(f"\nCost: $0.00")

# Modified: 2026-02-12T04:26:00-05:00 | Author: ANTIGRAVITY (Gemini)
# Other AIs: Please add a similar date/time/marker comment when modifying this file.
def cmd_emmht(router: SubagentRouter, args: list[str]):
    """Run EMMHT (Empirical Magic Memory Handoff Theory) simulations."""
    action = args[0] if args else "full"
    action_map = {
        "full": "--emmht-full",
        "retention": "--retention",
        "decay": "--decay",
        "rot": "--rot",
        "handoff": "--handoff",
        "compound": "--compound",
        "all": "--all",
    }
    flag = action_map.get(action, "--emmht-full")
    _print_header("emmht", f"emmht_simulation {action}")

    import subprocess, time as _time
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    python_exe = os.path.join(workspace, ".venv", "Scripts", "python.exe")
    if not os.path.exists(python_exe):
        python_exe = os.path.join(workspace, ".venv", "bin", "python")
    script = os.path.join(workspace, "slate", "emmht_simulation.py")

    t0 = _time.time()
    result = subprocess.run(
        [python_exe, script, flag],
        capture_output=True, text=True, cwd=workspace, timeout=120,
        encoding="utf-8",
    )
    elapsed = _time.time() - t0
    print(result.stdout)
    if result.stderr:
        print(f"[stderr]: {result.stderr}", file=sys.stderr)
    stats = {"dispatches": 1, "total_tokens": 0, "total_time_s": elapsed, "avg_tok_per_s": 0}
    _print_footer(stats)


COMMANDS = {
    "classify": cmd_classify,
    "plan": cmd_plan,
    "code": cmd_code,
    "review": cmd_review,
    "summarize": cmd_summarize,
    "analyze-file": cmd_analyze_file,
    "batch-classify": cmd_batch_classify,
    "chain": cmd_chain,
    "multi": cmd_multi,
    "reduce": cmd_reduce,
    "status": cmd_status,
    "breakthroughs": cmd_breakthroughs,
    "emmht": cmd_emmht,
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print("SLATE Copilot Dispatch — Delegate tasks to local Ollama subagents")
        print()
        print("Commands:")
        print("  classify <task>         Classify task: code/test/plan/docs/fix/deploy (slate-fast)")
        print("  plan <task>             Break into implementation steps (slate-planner)")
        print("  code <prompt>           Generate code (slate-coder)")
        print("  review [context]        Review code from stdin (slate-coder)")
        print("  summarize <text>        Compress text (slate-fast)")
        print("  analyze-file <path>     Analyze file purpose (slate-planner)")
        print("  batch-classify t1 t2    Classify multiple tasks in parallel")
        print('  chain <task>            Full: classify → plan → generate')
        print('  multi k1="v1" k2="v2"   Parallel dispatch multiple types')
        print("  reduce [type] <text>    Compress verbose output for token savings")
        print("  status                  Show dispatch statistics")
        print()
        print("Cost: $0.00 (all local GPU inference)")
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]

    if cmd not in COMMANDS:
        print(f"ERROR: Unknown command '{cmd}'. Use 'help' for available commands.")
        sys.exit(1)

    router = SubagentRouter(caller="copilot-session")
    COMMANDS[cmd](router, args)

if __name__ == "__main__":
    main()
