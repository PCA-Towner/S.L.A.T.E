#!/usr/bin/env python3
"""Deduplicate and clean training_pairs.jsonl.

# Modified: 2026-02-11T06:03:00Z | Author: COPILOT | Change: Create training data dedup script (Fix #4 — ~40% duplicate classify prompts detected)

Removes:
1. Exact duplicate prompt+response pairs
2. Near-duplicate classify prompts (same template, only last few chars differ)
3. Low-quality training pairs (function-name mismatches in code pairs)
4. Review responses that silently fix bugs without flagging them

Outputs:
- data/training_pairs.jsonl (overwritten, deduplicated)
- data/training_pairs_removed.jsonl (removed entries for audit)
- Summary stats to stdout
"""

import json
import hashlib
import re
import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
INPUT = WORKSPACE / "data" / "training_pairs.jsonl"
OUTPUT = WORKSPACE / "data" / "training_pairs.jsonl"
REMOVED = WORKSPACE / "data" / "training_pairs_removed.jsonl"


def normalize_classify_prompt(prompt: str) -> str:
    """Normalize classify prompts by stripping the variable task suffix."""
    # Classify prompts all share the same template — only the last ~20 chars differ
    marker = "Task: "
    if marker in prompt:
        # Get everything up to and including the last "Task: " occurrence
        idx = prompt.rfind(marker)
        task_text = prompt[idx + len(marker):]
        # Normalize to just first 3 words of the task
        words = task_text.strip().split()[:3]
        return prompt[:idx] + marker + " ".join(words)
    return prompt


def detect_function_mismatch(entry: dict) -> bool:
    """Detect if a code prompt asks for function X but response defines function Y."""
    if entry.get("task_type") != "code":
        return False
    prompt = entry.get("prompt", "")
    response = entry.get("response", "")

    # Extract function name from prompt (e.g., "called rate_limit" or "called is_healthy")
    prompt_match = re.search(r'called\s+(\w+)', prompt)
    if not prompt_match:
        return False

    expected_func = prompt_match.group(1)

    # Check if the response defines the expected function
    if f"def {expected_func}" not in response:
        # Response defines a different function — mismatch
        return True
    return False


def detect_silent_bug_fix(entry: dict) -> bool:
    """Detect review responses that silently fix bugs without explicitly flagging them."""
    if entry.get("task_type") != "review":
        return False
    response = entry.get("response", "")
    prompt = entry.get("prompt", "")

    # If the response contains a code block with different code but says "No bugs found"
    has_code = "```" in response
    says_no_bugs = any(phrase in response.lower() for phrase in [
        "no bugs", "no issues", "no security issues found",
        "no bugs or security issues found"
    ])
    # Check if the code was actually modified (the prompt code differs from response code)
    if has_code and says_no_bugs:
        # Extract code from prompt and response
        prompt_code = re.search(r'```(?:\w+)?\n(.+?)```', prompt, re.DOTALL)
        response_code = re.search(r'```(?:\w+)?\n(.+?)```', response, re.DOTALL)
        if prompt_code and response_code:
            p = prompt_code.group(1).strip()
            r = response_code.group(1).strip()
            if p != r:
                return True  # Code changed but said "no bugs"
    return False


def main():
    if not INPUT.exists():
        print(f"ERROR: {INPUT} not found")
        sys.exit(1)

    entries = []
    with open(INPUT, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    print(f"  Input: {len(entries)} training pairs")

    # Phase 1: Exact dedup (prompt + response hash)
    seen_hashes = set()
    exact_dupes = []
    unique = []
    for entry in entries:
        h = hashlib.md5(
            (entry.get("prompt", "") + entry.get("response", "")).encode()
        ).hexdigest()
        if h in seen_hashes:
            exact_dupes.append({"reason": "exact_duplicate", **entry})
        else:
            seen_hashes.add(h)
            unique.append(entry)

    print(f"  Exact duplicates removed: {len(exact_dupes)}")

    # Phase 2: Near-duplicate classify prompts
    classify_seen = set()
    classify_dupes = []
    phase2 = []
    for entry in unique:
        if entry.get("task_type") == "classify":
            norm = normalize_classify_prompt(entry.get("prompt", ""))
            key = hashlib.md5(
                (norm + entry.get("response", "")).encode()
            ).hexdigest()
            if key in classify_seen:
                classify_dupes.append({"reason": "near_duplicate_classify", **entry})
            else:
                classify_seen.add(key)
                phase2.append(entry)
        else:
            phase2.append(entry)

    print(f"  Near-duplicate classify removed: {len(classify_dupes)}")

    # Phase 3: Function-name mismatches
    mismatch_removed = []
    phase3 = []
    for entry in phase2:
        if detect_function_mismatch(entry):
            mismatch_removed.append({"reason": "function_name_mismatch", **entry})
        else:
            phase3.append(entry)

    print(f"  Function-name mismatches removed: {len(mismatch_removed)}")

    # Phase 4: Silent bug fixes in reviews
    silent_removed = []
    final = []
    for entry in phase3:
        if detect_silent_bug_fix(entry):
            silent_removed.append({"reason": "silent_bug_fix", **entry})
        else:
            final.append(entry)

    print(f"  Silent bug-fix reviews removed: {len(silent_removed)}")

    # Write results
    all_removed = exact_dupes + classify_dupes + mismatch_removed + silent_removed

    with open(OUTPUT, "w", encoding="utf-8") as f:
        for entry in final:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    with open(REMOVED, "w", encoding="utf-8") as f:
        for entry in all_removed:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    total_removed = len(entries) - len(final)
    pct = (total_removed / len(entries) * 100) if entries else 0
    print(f"\n  Result: {len(final)} pairs kept, {total_removed} removed ({pct:.1f}%)")
    print(f"  Written: {OUTPUT}")
    print(f"  Removed log: {REMOVED}")


if __name__ == "__main__":
    main()
