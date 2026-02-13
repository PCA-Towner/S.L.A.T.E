# test_slate_firestore_sync.py

import pytest
from unittest.mock import patch, MagicMock
from slate.slate_firestore_sync import FirestoreSync
import firebase_admin
from pathlib import Path
import unittest

TASK_FILE = Path("tasks.json")

@pytest.fixture
def sync():
    return FirestoreSync()

def test_available(sync):
    # Test that available property returns True if Firestore is configured and accessible
    with patch.object(firebase_admin, "initialize_app", MagicMock(return_value=True)):
        assert sync.available

def test_push_tasks_without_firestore(sync):
    # Test that push_tasks returns {"synced": False, "reason": "Firestore not available"} when Firestore is not available
    sync._available = False
    result = sync.push_tasks()
    assert result == {"synced": False, "reason": "Firestore not available"}

def test_push_tasks_without_task_file(sync):
    # Test that push_tasks returns {"synced": False, "reason": "No task file"} when there is no task file
    TASK_FILE.unlink(missing_ok=True)
    result = sync.push_tasks()
    assert result == {"synced": False, "reason": "No task file"}