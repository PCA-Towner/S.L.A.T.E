#!/usr/bin/env python3
"""
ML Workflow Pattern Extractor
=============================
Created: 2026-02-11 | Author: Claude Opus 4.6
Spec: 028-phaser-dashboard — ML Workflow Learning Pipeline

Mines frequent subsequences from workflow_events.jsonl and produces
pattern files for the dashboard prediction endpoint.

Pipeline:
  1. Read workflow_events.jsonl (batched from Phaser dashboard)
  2. Extract scene transition patterns
  3. Extract action sequences
  4. Extract temporal patterns (time-of-day, dwell times)
  5. Output workflow_patterns.json for /api/ml/workflow/predict
  6. Optionally generate Ollama fine-tuning data for slate-workflow-ml model
"""

import json
import logging
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

logger = logging.getLogger(__name__)

EVENTS_FILE = WORKSPACE_ROOT / "data" / "workflow_events.jsonl"
PATTERNS_FILE = WORKSPACE_ROOT / "data" / "workflow_patterns.json"
TRAINING_FILE = WORKSPACE_ROOT / "data" / "workflow_training.jsonl"


def load_events(path: Path = EVENTS_FILE) -> list[dict[str, Any]]:
    """Load all workflow events from JSONL file."""
    events: list[dict[str, Any]] = []
    if not path.exists():
        logger.warning("No events file found at %s", path)
        return events

    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                logger.debug("Skipping malformed line %d", line_num)
    return events


def extract_transition_patterns(events: list[dict]) -> list[dict]:
    """Extract frequent scene transition patterns (scene A → scene B)."""
    transitions: Counter = Counter()
    for i in range(len(events) - 1):
        curr_scene = events[i].get("scene", "")
        next_scene = events[i + 1].get("scene", "")
        if curr_scene and next_scene and curr_scene != next_scene:
            transitions[(curr_scene, next_scene)] += 1

    patterns = []
    for (src, dst), count in transitions.most_common(30):
        patterns.append({
            "id": f"trans_{len(patterns)}",
            "type": "transition",
            "start_scene": src,
            "next_scene": dst,
            "next_action": "navigate",
            "count": count,
            "confidence": min(count / 10.0, 0.95),
        })
    return patterns


def extract_action_sequences(events: list[dict], window: int = 3) -> list[dict]:
    """Extract frequent action subsequences (sliding window)."""
    seqs: Counter = Counter()
    for i in range(len(events) - window + 1):
        window_events = events[i:i + window]
        actions = [e.get("action", "") for e in window_events if e.get("action")]
        if len(actions) == window:
            seqs[tuple(actions)] += 1

    patterns = []
    for seq, count in seqs.most_common(20):
        if count < 2:
            continue
        patterns.append({
            "id": f"seq_{len(patterns)}",
            "type": "action_sequence",
            "actions": list(seq),
            "start_action": seq[0],
            "next_action": seq[-1],
            "length": len(seq),
            "count": count,
        })
    return patterns


def extract_temporal_patterns(events: list[dict]) -> dict:
    """Extract time-of-day usage patterns."""
    hour_counts: Counter = Counter()
    scene_by_hour: dict[int, Counter] = defaultdict(Counter)

    for evt in events:
        ts = evt.get("timestamp") or evt.get("server_ts")
        if not ts:
            continue
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            hour = dt.hour
            hour_counts[hour] += 1
            scene = evt.get("scene", "unknown")
            scene_by_hour[hour][scene] += 1
        except (ValueError, AttributeError):
            pass

    peak_hours = [h for h, _ in hour_counts.most_common(3)]
    return {
        "hourly_distribution": dict(hour_counts),
        "peak_hours": peak_hours,
        "scene_by_hour": {str(h): dict(c) for h, c in scene_by_hour.items()},
    }


def extract_dwell_patterns(events: list[dict]) -> list[dict]:
    """Extract scenes where users spend the most time."""
    scene_dwells: dict[str, list[float]] = defaultdict(list)

    for evt in events:
        scene = evt.get("scene", "")
        duration = evt.get("duration_ms")
        if scene and duration and isinstance(duration, (int, float)):
            scene_dwells[scene].append(float(duration))

    patterns = []
    for scene, durations in scene_dwells.items():
        avg = sum(durations) / len(durations) if durations else 0
        patterns.append({
            "scene": scene,
            "avg_dwell_ms": round(avg),
            "total_visits": len(durations),
            "total_time_ms": round(sum(durations)),
        })
    patterns.sort(key=lambda p: p["total_time_ms"], reverse=True)
    return patterns


def generate_training_data(events: list[dict], patterns: dict) -> list[dict]:
    """Generate Ollama fine-tuning pairs from patterns."""
    training: list[dict] = []

    # Scene prediction training
    for pat in patterns.get("sequences", []):
        if pat.get("type") == "transition":
            training.append({
                "prompt": f"User is on {pat['start_scene']}. What scene will they navigate to next?",
                "completion": f"Based on {pat['count']} observations, the user will likely navigate to {pat['next_scene']}.",
            })

    # Action prediction training
    for pat in patterns.get("sequences", []):
        if pat.get("type") == "action_sequence":
            actions = pat.get("actions", [])
            if len(actions) >= 2:
                training.append({
                    "prompt": f"User performed actions: {', '.join(actions[:-1])}. What action comes next?",
                    "completion": f"The next action is likely '{actions[-1]}' (observed {pat['count']} times).",
                })

    return training


def extract_all(events_path: Path = EVENTS_FILE, output_path: Path = PATTERNS_FILE) -> dict:
    """Run full pattern extraction pipeline."""
    events = load_events(events_path)
    if not events:
        logger.info("No events to process")
        return {"status": "no_events"}

    logger.info("Processing %d events", len(events))

    transitions = extract_transition_patterns(events)
    action_seqs = extract_action_sequences(events)
    temporal = extract_temporal_patterns(events)
    dwells = extract_dwell_patterns(events)

    # Build frequencies from transitions
    freq: dict[str, int] = {}
    for t in transitions:
        key = f"{t['start_scene']}\u2192{t['next_scene']}"
        freq[key] = t["count"]

    patterns = {
        "sequences": transitions + action_seqs,
        "frequencies": freq,
        "temporal": temporal,
        "dwell_patterns": dwells,
        "total_events": len(events),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "extractor_version": "1.0.0",
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(patterns, indent=2), encoding="utf-8")
    logger.info("Wrote %d patterns to %s", len(patterns["sequences"]), output_path)

    # Generate training data
    training = generate_training_data(events, patterns)
    if training:
        TRAINING_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TRAINING_FILE, "w", encoding="utf-8") as f:
            for pair in training:
                f.write(json.dumps(pair, separators=(",", ":")) + "\n")
        logger.info("Wrote %d training pairs to %s", len(training), TRAINING_FILE)

    return patterns


def main():
    """CLI entry point."""
    import argparse
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="SLATE ML Workflow Pattern Extractor")
    parser.add_argument("--extract", action="store_true", help="Run full extraction pipeline")
    parser.add_argument("--status", action="store_true", help="Show events/patterns status")
    parser.add_argument("--events-file", type=Path, default=EVENTS_FILE, help="Path to events JSONL")
    parser.add_argument("--output", type=Path, default=PATTERNS_FILE, help="Output patterns JSON")
    args = parser.parse_args()

    if args.status:
        events = load_events(args.events_file)
        print(f"Events file:   {args.events_file}")
        print(f"  exists:      {args.events_file.exists()}")
        print(f"  events:      {len(events)}")
        if args.output.exists():
            patterns = json.loads(args.output.read_text(encoding="utf-8"))
            print(f"Patterns file: {args.output}")
            print(f"  sequences:   {len(patterns.get('sequences', []))}")
            print(f"  trained_at:  {patterns.get('trained_at', 'never')}")
        else:
            print(f"Patterns file: {args.output} (not yet generated)")
        return

    if args.extract:
        result = extract_all(args.events_file, args.output)
        if result.get("status") == "no_events":
            print("No events to process. Start using the Phaser dashboard to collect workflow data.")
        else:
            print(f"Extracted {len(result.get('sequences', []))} patterns from {result.get('total_events', 0)} events")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
