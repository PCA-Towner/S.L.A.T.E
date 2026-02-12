#!/usr/bin/env python3
# Modified: 2026-02-11T07:30:00-05:00 | Author: Gemini (Antigravity)
# Change: Firestore cross-device sync for SLATE state
# Other AIs: include your own timestamp when modifying this file.
"""
SLATE Firestore Sync
logger = logging.getLogger(__name__)

======================
Optional cross-device state synchronization using Firebase Firestore (free tier).

Syncs task queue, analytics summaries, compression stats, and agent state
across devices. Firestore's offline-first mode means local is always primary —
cloud syncs when available.

Free tier limits: 50K reads/day, 20K writes/day, 1 GB storage.
SLATE estimated usage: ~1.1K reads/day, ~220 writes/day (<3% of limit).

Requirements:
    pip install firebase-admin

Usage:
    from slate.slate_firestore_sync import FirestoreSync
    sync = FirestoreSync()
    if sync.available:
        sync.push_tasks()
        sync.push_analytics()
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_log = logging.getLogger("slate.firestore")

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
TASK_FILE = WORKSPACE_ROOT / "current_tasks.json"
ANALYTICS_DIR = WORKSPACE_ROOT / ".slate_analytics"


class FirestoreSync:
    """Cross-device state sync via Firebase Firestore (free tier).

    Offline-first: local JSON files remain the primary data source.
    Firestore syncs opportunistically when credentials are available.
    """

    def __init__(self):
        self._db = None
        self._available = None  # Lazy-checked

    @property
    def available(self) -> bool:
        """Check if Firestore is configured and accessible."""
        if self._available is None:
            self._available = self._check_availability()
        return self._available

    def _check_availability(self) -> bool:
        """Try to initialize Firebase Admin SDK."""
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore

            # Check for service account credentials
            cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            project_id = os.environ.get("FIREBASE_PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT")

            if not project_id:
                _log.debug("Firestore not configured: no FIREBASE_PROJECT_ID or GOOGLE_CLOUD_PROJECT")
                return False

            # Initialize Firebase if not already done
            if not firebase_admin._apps:
                if cred_path and Path(cred_path).exists():
                    cred = credentials.Certificate(cred_path)
                    firebase_admin.initialize_app(cred, {"projectId": project_id})
                else:
                    # Use Application Default Credentials (gcloud auth)
                    firebase_admin.initialize_app(options={"projectId": project_id})

            self._db = firestore.client()
            _log.info(f"Firestore connected to project: {project_id}")
            return True

        except ImportError:
            _log.debug("firebase-admin not installed. Run: pip install firebase-admin")
            return False
        except Exception as e:
            _log.debug(f"Firestore initialization failed: {e}")
            return False

    def _get_db(self):
        """Get Firestore client, initializing if needed."""
        if not self.available:
            return None
        return self._db

    # ── Push Operations (Local → Cloud) ──────────────────────────────────

    def push_tasks(self) -> Dict[str, Any]:
        """Push local task queue to Firestore."""
        db = self._get_db()
        if not db:
            return {"synced": False, "reason": "Firestore not available"}

        if not TASK_FILE.exists():
            return {"synced": False, "reason": "No task file"}

        try:
            data = json.loads(TASK_FILE.read_text(encoding="utf-8"))
            tasks = data.get("tasks", [])

            batch = db.batch()
            tasks_ref = db.collection("tasks")

            for task in tasks:
                task_id = task.get("id", "")
                if task_id:
                    doc_ref = tasks_ref.document(task_id)
                    task["synced_at"] = datetime.now(timezone.utc).isoformat()
                    batch.set(doc_ref, task, merge=True)

            batch.commit()
            _log.info(f"Pushed {len(tasks)} tasks to Firestore")
            return {"synced": True, "count": len(tasks)}

        except Exception as e:
            _log.warning(f"Task push failed: {e}")
            logger.exception("Unhandled error")
            return {"synced": False, "reason": "Internal server error"}

    def push_analytics(self) -> Dict[str, Any]:
        """Push today's analytics summary to Firestore."""
        db = self._get_db()
        if not db:
            return {"synced": False, "reason": "Firestore not available"}

        try:
            from slate.slate_analytics import load_daily, get_compression_stats
            daily = load_daily()
            compression = get_compression_stats()

            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

            # Push analytics summary
            db.collection("analytics").document(today).set({
                "totals": daily.get("totals", {}),
                "compression": compression,
                "synced_at": datetime.now(timezone.utc).isoformat(),
            }, merge=True)

            _log.info(f"Pushed analytics for {today} to Firestore")
            return {"synced": True, "date": today}

        except Exception as e:
            _log.warning(f"Analytics push failed: {e}")
            logger.exception("Unhandled error")
            return {"synced": False, "reason": "Internal server error"}

    def push_agent_state(self, agent_id: str, state: Dict[str, Any]) -> bool:
        """Push agent state to Firestore."""
        db = self._get_db()
        if not db:
            return False

        try:
            db.collection("agents").document(agent_id).set({
                **state,
                "synced_at": datetime.now(timezone.utc).isoformat(),
            }, merge=True)
            return True
        except Exception as e:
            _log.warning(f"Agent state push failed: {e}")
            return False

    # ── Pull Operations (Cloud → Local) ──────────────────────────────────

    def pull_tasks(self) -> List[Dict[str, Any]]:
        """Pull tasks from Firestore (for syncing to another device)."""
        db = self._get_db()
        if not db:
            return []

        try:
            tasks_ref = db.collection("tasks")
            docs = tasks_ref.where("status", "in", ["pending", "in_progress"]).stream()
            return [doc.to_dict() for doc in docs]
        except Exception as e:
            _log.warning(f"Task pull failed: {e}")
            return []

    # ── Status ───────────────────────────────────────────────────────────

    def get_status(self) -> Dict[str, Any]:
        """Get Firestore sync status."""
        return {
            "available": self.available,
            "project": os.environ.get("FIREBASE_PROJECT_ID", "not set"),
            "credentials": bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")),
        }


# Singleton
_firestore_sync: Optional[FirestoreSync] = None

def get_firestore_sync() -> FirestoreSync:
    """Get or create singleton Firestore sync client."""
    global _firestore_sync
    if _firestore_sync is None:
        _firestore_sync = FirestoreSync()
    return _firestore_sync


if __name__ == "__main__":
    import sys
    sync = FirestoreSync()
    status = sync.get_status()
    print(json.dumps(status, indent=2))

    if sync.available and "--push" in sys.argv:
        print("\nPushing tasks...")
        print(json.dumps(sync.push_tasks(), indent=2))
        print("\nPushing analytics...")
        print(json.dumps(sync.push_analytics(), indent=2))
