# test_discord_onboarding.py

import pytest
from slate.discord_onboarding import DISCORD_AVAILABLE, ROLE_DEFINITIONS, get_security_gate, get_community_manager
from slate.discord_security import SecurityGateMock
from slate.slate_community import CommunityManagerMock

# Mocking dependencies
@pytest.fixture
def mock_dependencies():
    return {
        "get_security_gate": lambda: SecurityGateMock(),
        "get_community_manager": lambda: CommunityManagerMock()
    }

def test_discord_available_import(mock_dependencies):
    assert DISCORD_AVAILABLE == True

def test_role_definitions(mock_dependencies):
    assert len(ROLE_DEFINITIONS) == 2
    assert ROLE_DEFINITIONS[0]["name"] == "SLATE Owner"
    assert ROLE_DEFINITIONS[1]["name"] == "SLATE Builder"

def test_get_security_gate_and_community_manager(mock_dependencies):
    security_gate = get_security_gate()
    community_manager = get_community_manager()

    assert isinstance(security_gate, SecurityGateMock)
    assert isinstance(community_manager, CommunityManagerMock)