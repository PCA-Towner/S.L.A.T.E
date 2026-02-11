# Modified: 2026-02-10T19:00:00Z | Author: SLATE-SELF-REPAIR | Change: Add self-healing prompt ingestion loop
"""
SLATE Self-Ingestion Skill
===========================
Detects parse errors in SLATE modules, ingests fix prompts into ChromaDB
(collection="self_repair"), and queues repair tasks into current_tasks.json.

Usage:
    python skills/slate_self_ingest.py --scan          # Scan all slate/ modules for SyntaxErrors
    python skills/slate_self_ingest.py --ingest "text"  # Ingest a fix prompt into ChromaDB
    python skills/slate_self_ingest.py --status         # Show self-repair collection status
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import py_compile
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
CHROMA_DIR = WORKSPACE_ROOT / ".slate_chroma"
TASKS_FILE = WORKSPACE_ROOT / "current_tasks.json"
COLLECTION_NAME = "self_repair"


def _get_chroma_client():
    """Get ChromaDB PersistentClient (lazy import)."""
    try:
        from chromadb import PersistentClient
        os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
        return PersistentClient(str(CHROMA_DIR))
    except ImportError:
        print("[WARN] chromadb not installed — ingestion skipped")
        return None


def scan_modules() -> list[dict]:
    """Scan all .py files in slate/ and root for SyntaxErrors."""
    errors = []
    scan_dirs = [
        WORKSPACE_ROOT / "slate",
        WORKSPACE_ROOT / "agents",
        WORKSPACE_ROOT / "skills",
    ]
    scan_files = [
        WORKSPACE_ROOT / "install_slate.py",
        WORKSPACE_ROOT / "slate_startup.py",
    ]

    for scan_dir in scan_dirs:
        if scan_dir.is_dir():
            scan_files.extend(scan_dir.glob("*.py"))

    for py_file in scan_files:
        if not py_file.exists():
            continue
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as e:
            errors.append({
                "file": str(py_file.relative_to(WORKSPACE_ROOT)),
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

    return errors


def ingest_fix(prompt_text: str, collection: str = COLLECTION_NAME,
               doc_id: str | None = None) -> bool:
    """Ingest a fix prompt into ChromaDB self_repair collection."""
    client = _get_chroma_client()
    if client is None:
        return False

    coll = client.get_or_create_collection(collection)
    if doc_id is None:
        doc_id = f"fix_{hashlib.sha256(prompt_text.encode()).hexdigest()[:12]}"

    coll.add(
        documents=[prompt_text],
        ids=[doc_id],
        metadatas=[{
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "author": "SLATE-SELF-REPAIR",
            "type": "fix_prompt",
        }],
    )
    print(f"[OK] Ingested fix '{doc_id}' into collection '{collection}'")
    return True


def add_repair_task(description: str, file_path: str = "") -> bool:
    """Add a self-repair task to current_tasks.json."""
    tasks = []
    if TASKS_FILE.exists():
        try:
            with open(TASKS_FILE, "r", encoding="utf-8") as f:
                tasks = json.load(f)
        except (json.JSONDecodeError, OSError):
            tasks = []

    task = {
        "id": f"self-repair-{int(time.time())}",
        "title": f"Self-Repair: {description}",
        "status": "pending",
        "priority": "high",
        "category": "self-repair",
        "file": file_path,
        "created": datetime.now(timezone.utc).isoformat(),
        "agent": "SLATE-SELF-REPAIR",
    }
    tasks.append(task)

    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)
    print(f"[OK] Added repair task: {task['id']}")
    return True


def show_status():
    """Show self-repair collection status."""
    client = _get_chroma_client()
    if client is None:
        print("[WARN] ChromaDB not available")
        return

    try:
        coll = client.get_or_create_collection(COLLECTION_NAME)
        count = coll.count()
        print(f"Collection '{COLLECTION_NAME}': {count} documents")
        if count > 0:
            peek = coll.peek(limit=5)
            for i, doc_id in enumerate(peek["ids"]):
                meta = peek["metadatas"][i] if peek["metadatas"] else {}
                print(f"  - {doc_id}: {meta.get('timestamp', 'unknown')}")
    except Exception as e:
        print(f"[ERROR] {e}")


def auto_repair():
    """Full self-healing loop: scan → ingest errors → queue tasks."""
    print("=== SLATE Self-Repair Scan ===")
    errors = scan_modules()

    if not errors:
        print("[OK] All modules compile cleanly — no repairs needed")
        return True

    print(f"[WARN] Found {len(errors)} module(s) with errors:")
    for err in errors:
        print(f"  - {err['file']}: {err['error'][:120]}")
        prompt = (
            f"Fix SyntaxError in {err['file']}:\n"
            f"{err['error']}\n"
            f"Timestamp: {err['timestamp']}"
        )
        ingest_fix(prompt)
        add_repair_task(f"SyntaxError in {err['file']}", err["file"])

    return False


def main():
    parser = argparse.ArgumentParser(description="SLATE Self-Repair Ingestion")
    parser.add_argument("--scan", action="store_true", help="Scan modules for errors")
    parser.add_argument("--ingest", type=str, help="Ingest a fix prompt")
    parser.add_argument("--status", action="store_true", help="Show collection status")
    parser.add_argument("--auto", action="store_true", help="Full auto-repair loop")
    args = parser.parse_args()

    if args.scan:
        errors = scan_modules()
        if errors:
            for e in errors:
                print(f"  [ERR] {e['file']}: {e['error'][:120]}")
            sys.exit(1)
        else:
            print("[OK] All modules compile cleanly")
    elif args.ingest:
        ingest_fix(args.ingest)
    elif args.status:
        show_status()
    elif args.auto:
        ok = auto_repair()
        sys.exit(0 if ok else 1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
