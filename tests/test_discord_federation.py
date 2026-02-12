# tests/test_discord_federation.py

import pytest
from slate.discord_federation import FederationPeer, hash_peer_id

def test_federation_peer_init():
    """Test initialization of FederationPeer."""
    peer = FederationPeer("1234567890", "test_user")
    assert peer.peer_id == "1234567890"
    assert peer.github_username == "test_user"

def test_hash_peer_id():
    """Test hashing of peer_id."""
    github_username = "test_user"
    hashed_peer_id = hash_peer_id(github_username)
    assert isinstance(hashed_peer_id, str)
    assert len(hashed_peer_id) == 64

def test_federation_peer_str_representation():
    """Test string representation of FederationPeer."""
    peer = FederationPeer("1234567890", "test_user")
    assert str(peer) == "<FederationPeer: 1234567890 (test_user)>"