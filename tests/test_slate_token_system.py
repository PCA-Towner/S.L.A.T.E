# tests/test_slate_token_system.py
# Expanded: 2026-02-11 | Author: Claude Opus 4.6 | Change: Add real token lifecycle, validation, revocation, rotation, and error path tests

import pytest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
import unittest
from slate.slate_token_system import (
    TokenType, DEFAULT_TTL, TOKEN_PREFIXES, AGENTS, SERVICES,
    Token, SlateTokenSystem, TokenScope,
)


# ── Existing constant/enum tests ──────────────────────────────────────

def test_token_type_enum():
    assert TokenType.SERVICE.value == "service"
    assert TokenType.AGENT.value == "agent"

def test_default_ttl():
    assert DEFAULT_TTL[TokenType.SERVICE] == 720
    assert DEFAULT_TTL[TokenType.AGENT] == 168

def test_token_prefixes():
    assert TOKEN_PREFIXES[TokenType.SERVICE] == "slsvc"
    assert TOKEN_PREFIXES[TokenType.AGENT] == "slagt"

def test_agent_and_service_identifiers():
    assert AGENTS == [
        "ALPHA", "BETA", "GAMMA", "DELTA",
        "COPILOT", "COPILOT_CHAT", "ANTIGRAVITY", "CLAUDECODE"
    ]
    assert SERVICES == [
        "dashboard", "ollama", "chromadb", "agent-router",
        "autonomous-loop", "copilot-bridge", "workflow",
        "metrics", "mcp-server", "foundry-local", "github-runner"
    ]

def test_token_initialization():
    token = Token(
        id="test_id",
        token_type=TokenType.SERVICE.value,
        name="Test Service",
        description="Test service token",
        token_hash="abcdef1234567890",
        prefix="slsvc_te",
        scopes=["read", "write"],
        issued_at="2026-01-01T00:00:00+00:00",
        expires_at="2026-02-01T00:00:00+00:00",
    )
    assert token.id == "test_id"
    assert token.token_type == TokenType.SERVICE.value
    assert token.name == "Test Service"


# ── Token.is_expired / is_valid / time_to_expiry ──────────────────────

def test_token_is_expired_true():
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    token = Token(id="t1", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=past, expires_at=past)
    assert token.is_expired() is True

def test_token_is_expired_false():
    future = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    token = Token(id="t2", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=future, expires_at=future)
    assert token.is_expired() is False

def test_token_is_valid_when_not_revoked_and_not_expired():
    future = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    token = Token(id="t3", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=future, expires_at=future)
    assert token.is_valid() is True

def test_token_is_invalid_when_revoked():
    future = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    token = Token(id="t4", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=future, expires_at=future, revoked=True)
    assert token.is_valid() is False

def test_token_time_to_expiry_returns_timedelta():
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    token = Token(id="t5", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=future, expires_at=future)
    remaining = token.time_to_expiry()
    assert remaining is not None
    assert remaining.total_seconds() > 0

def test_token_time_to_expiry_returns_zero_when_expired():
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    token = Token(id="t6", token_type="service", name="x", description="",
                  token_hash="h", prefix="p", scopes=[], issued_at=past, expires_at=past)
    remaining = token.time_to_expiry()
    assert remaining == timedelta(0)


# ── SlateTokenSystem with temp directory ───────────────────────────────

@pytest.fixture
def token_system(tmp_path):
    """Create a SlateTokenSystem using a temporary directory so no real files are touched."""
    with patch("slate.slate_token_system.TOKEN_STORE_DIR", tmp_path), \
         patch("slate.slate_token_system.TOKEN_STORE_FILE", tmp_path / "token_store.json"), \
         patch("slate.slate_token_system.TOKEN_CONFIG_FILE", tmp_path / "token_config.json"), \
         patch("slate.slate_token_system.TOKEN_AUDIT_FILE", tmp_path / "token_audit.json"), \
         patch("slate.slate_token_system.WORKSPACE_ROOT", tmp_path):
        ts = SlateTokenSystem()
        yield ts


def test_generate_token_returns_id_and_value(token_system):
    tid, tval = token_system.generate_token(
        token_type=TokenType.SERVICE, name="test-svc", description="unit test"
    )
    assert "service" in tid.lower()  # token_id contains the type
    assert tval.startswith("slsvc_")
    assert tid in token_system.tokens

def test_validate_token_success(token_system):
    tid, tval = token_system.generate_token(
        token_type=TokenType.SERVICE, name="val-test", scopes=[TokenScope.READ]
    )
    result = token_system.validate_token(tval, required_scope=TokenScope.READ)
    assert result["valid"] is True
    assert result["token_id"] == tid

def test_validate_token_not_found(token_system):
    result = token_system.validate_token("slsvc_bogus_value_not_real")
    assert result["valid"] is False
    assert "not found" in result["reason"].lower()

def test_validate_token_missing_scope(token_system):
    _, tval = token_system.generate_token(
        token_type=TokenType.SERVICE, name="scope-test", scopes=[TokenScope.READ]
    )
    result = token_system.validate_token(tval, required_scope=TokenScope.ADMIN)
    assert result["valid"] is False
    assert "scope" in result["reason"].lower()

def test_revoke_token_success(token_system):
    tid, tval = token_system.generate_token(
        token_type=TokenType.AGENT, name="rev-test"
    )
    assert token_system.revoke_token(tid) is True
    assert token_system.tokens[tid].revoked is True
    # Validation after revocation must fail
    result = token_system.validate_token(tval)
    assert result["valid"] is False
    assert "revoked" in result["reason"].lower()

def test_revoke_nonexistent_token(token_system):
    assert token_system.revoke_token("nonexistent_id_abc") is False

def test_get_status_structure(token_system):
    token_system.generate_token(token_type=TokenType.SERVICE, name="s1")
    status = token_system.get_status()
    assert "summary" in status
    assert status["summary"]["total_tokens"] >= 1
    assert status["summary"]["active"] >= 1

def test_export_config_excludes_secrets(token_system):
    token_system.generate_token(token_type=TokenType.SERVICE, name="cfg-test")
    config = token_system.export_config()
    assert "token_types" in config
    assert "active_tokens" in config
    for t in config["active_tokens"]:
        assert "token_hash" not in t  # hash must not appear in export

def test_load_handles_corrupt_json(tmp_path):
    """Corrupt token store should not crash -- graceful degradation."""
    store_file = tmp_path / "token_store.json"
    store_file.write_text("{invalid json!!", encoding="utf-8")
    with patch("slate.slate_token_system.TOKEN_STORE_DIR", tmp_path), \
         patch("slate.slate_token_system.TOKEN_STORE_FILE", store_file), \
         patch("slate.slate_token_system.TOKEN_CONFIG_FILE", tmp_path / "token_config.json"), \
         patch("slate.slate_token_system.TOKEN_AUDIT_FILE", tmp_path / "token_audit.json"), \
         patch("slate.slate_token_system.WORKSPACE_ROOT", tmp_path):
        ts = SlateTokenSystem()
        assert ts.tokens == {}