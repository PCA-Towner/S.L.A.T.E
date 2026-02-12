# test_slate_community.py

import pytest
from slate.slate_community import CommunityMember, TierCheck

def test_community_member_init():
    member = CommunityMember("test_user_hash")
    assert member.user_hash == "test_user_hash"
    assert member.tier == 0
    assert member.github_username == ""
    assert not member.has_fork
    assert member.fork_commits == 0
    assert member.registered_at == ""
    assert member.last_verified == ""
    assert member.questions_today == 0
    assert member.questions_date == ""
    assert member.total_questions == 0
    assert member.total_feedback == 0
    assert member.reputation == 0

def test_community_member_update():
    member = CommunityMember("test_user_hash")
    member.github_username = "test_github_username"
    member.has_fork = True
    member.fork_commits = 10
    member.registered_at = datetime.now(timezone.utc).isoformat()
    assert member.github_username == "test_github_username"
    assert member.has_fork is True
    assert member.fork_commits == 10

def test_tier_check_init():
    check = TierCheck(True, 1, "Tier Name", 5, 10)
    assert check.allowed is True
    assert check.tier == 1
    assert check.tier_name == "Tier Name"
    assert check.remaining == 5
    assert check.limit == 10
    assert check.reason == ""