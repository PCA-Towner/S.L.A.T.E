# tests/test_slate_fork_manager.py
# Modified: 2026-02-12T21:15:00Z | Author: COPILOT | Change: Add PII redaction tests for ForkConfig.to_safe_dict()

from slate.slate_fork_manager import ForkConfig, SLATE_UPSTREAM, PROTECTED_FILES, REQUIRED_FILES

def test_fork_config_initialization():
    config = ForkConfig("test_user", "test@example.com")
    assert config.user_name == "test_user"
    assert config.user_email == "test@example.com"
    assert config.upstream_url == SLATE_UPSTREAM
    assert config.fork_source == "upstream"

def test_fork_config_to_dict_and_from_dict():
    config = ForkConfig("test_user", "test@example.com")
    config_dict = config.to_dict()
    new_config = ForkConfig.from_dict(config_dict)
    assert new_config.user_name == config.user_name
    assert new_config.user_email == config.user_email

def test_protected_files_and_required_files():
    assert isinstance(PROTECTED_FILES, list)
    assert len(PROTECTED_FILES) > 0  # Has protected file patterns
    assert REQUIRED_FILES  # Check if required files list is not empty


def test_fork_config_to_safe_dict_redacts_email():
    """to_safe_dict() must redact the user email."""
    config = ForkConfig("alice_smith", "alice.smith@example.com")
    safe = config.to_safe_dict()
    assert "alice.smith@example.com" not in safe["user_email"]
    assert "al***@example.com" == safe["user_email"]


def test_fork_config_to_safe_dict_redacts_name():
    """to_safe_dict() must redact the user name."""
    config = ForkConfig("alice_smith", "alice@example.com")
    safe = config.to_safe_dict()
    assert "alice_smith" not in safe["user_name"]
    assert safe["user_name"] == "al***"


def test_fork_config_to_safe_dict_preserves_other_fields():
    """to_safe_dict() preserves non-PII fields."""
    config = ForkConfig("bob", "bob@example.com")
    config.fork_url = "https://github.com/bob/S.L.A.T.E"
    safe = config.to_safe_dict()
    assert safe["upstream_url"] == SLATE_UPSTREAM
    assert safe["fork_source"] == "upstream"


def test_fork_config_to_safe_dict_short_name():
    """Short username (<=2 chars) still gets redaction suffix."""
    config = ForkConfig("ab", "ab@x.com")
    safe = config.to_safe_dict()
    assert safe["user_name"] == "ab***"
    assert "ab@x.com" not in safe["user_email"]