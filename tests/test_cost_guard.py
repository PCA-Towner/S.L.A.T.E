# Modified: 2026-02-12T00:00:00Z | Author: Claude Opus 4.6
# Change: Tests for slate/cost_guard.py — cost enforcement, subscription gating, routing rewrite
"""Tests for the SLATE Cost Guard — Subscription & Cost Enforcement."""

import json
import tempfile
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path


# Patch analytics dir before import
_temp_dir = tempfile.mkdtemp(prefix="slate_cost_test_")

import slate.cost_guard as cg

# Override paths for testing
cg.ANALYTICS_DIR = Path(_temp_dir)
cg.COST_STATE_FILE = cg.ANALYTICS_DIR / "cost_guard_state.json"
cg.APPROVAL_LOG = cg.ANALYTICS_DIR / "cost_approvals.jsonl"
cg.COST_AUDIT_LOG = cg.ANALYTICS_DIR / "cost_audit.jsonl"


# ═══════════════════════════════════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════════════════════════════════

class TestEnums:
    def test_provider_cost_tier_values(self):
        assert cg.ProviderCostTier.FREE.value == "free"
        assert cg.ProviderCostTier.METERED.value == "metered"
        assert cg.ProviderCostTier.PAID.value == "paid"

    def test_cost_decision_values(self):
        assert cg.CostDecision.ALLOW_FREE.value == "allow_free"
        assert cg.CostDecision.REQUIRE_APPROVAL.value == "require_approval"
        assert cg.CostDecision.DENY_OVER_LIMIT.value == "deny_over_limit"


# ═══════════════════════════════════════════════════════════════════════════════
# Provider Classification
# ═══════════════════════════════════════════════════════════════════════════════

class TestProviderClassification:
    def test_local_providers_are_free(self):
        free_providers = ["ollama", "vllm", "lmstudio", "foundry"]
        for p in free_providers:
            assert cg.PROVIDER_COSTS[p] == cg.ProviderCostTier.FREE, f"{p} should be FREE"

    def test_subscription_providers_are_metered(self):
        metered = ["copilot", "github_models", "claude_code", "gemini"]
        for p in metered:
            assert cg.PROVIDER_COSTS[p] == cg.ProviderCostTier.METERED, f"{p} should be METERED"

    def test_api_providers_are_paid(self):
        paid = ["anthropic_api", "openai_api", "azure_openai"]
        for p in paid:
            assert cg.PROVIDER_COSTS[p] == cg.ProviderCostTier.PAID, f"{p} should be PAID"


# ═══════════════════════════════════════════════════════════════════════════════
# CostCheckResult
# ═══════════════════════════════════════════════════════════════════════════════

class TestCostCheckResult:
    def test_to_dict_serializes_enums(self):
        result = cg.CostCheckResult(
            decision=cg.CostDecision.ALLOW_FREE,
            provider="ollama",
            cost_tier=cg.ProviderCostTier.FREE,
        )
        d = result.to_dict()
        assert d["decision"] == "allow_free"
        assert d["cost_tier"] == "free"
        assert isinstance(d, dict)

    def test_json_serializable(self):
        result = cg.CostCheckResult(
            decision=cg.CostDecision.REQUIRE_APPROVAL,
            provider="anthropic_api",
            cost_tier=cg.ProviderCostTier.PAID,
            estimated_cost_usd=0.0015,
        )
        json_str = json.dumps(result.to_dict())
        assert "require_approval" in json_str


# ═══════════════════════════════════════════════════════════════════════════════
# CostGuard — Core Logic
# ═══════════════════════════════════════════════════════════════════════════════

class TestCostGuard:
    def setup_method(self):
        # Clean state for each test
        cg.ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        for f in [cg.COST_STATE_FILE, cg.APPROVAL_LOG, cg.COST_AUDIT_LOG]:
            if f.exists():
                f.unlink()

    def test_free_provider_always_allowed(self):
        guard = cg.CostGuard()
        result = guard.check("ollama", "test task")
        assert result.decision == cg.CostDecision.ALLOW_FREE
        assert result.estimated_cost_usd == 0.0

    def test_free_provider_vllm(self):
        guard = cg.CostGuard()
        result = guard.check("vllm")
        assert result.decision == cg.CostDecision.ALLOW_FREE

    def test_free_provider_lmstudio(self):
        guard = cg.CostGuard()
        result = guard.check("lmstudio")
        assert result.decision == cg.CostDecision.ALLOW_FREE

    def test_metered_provider_within_limits(self):
        guard = cg.CostGuard()
        result = guard.check("copilot", "code completion")
        assert result.decision == cg.CostDecision.ALLOW_METERED

    def test_metered_provider_tracks_usage(self):
        guard = cg.CostGuard()
        guard.check("github_models", "test")
        usage = guard._get_usage("github_models")
        assert usage.requests_today >= 1

    def test_metered_provider_over_daily_limit(self):
        guard = cg.CostGuard()
        # Exhaust daily limit
        usage = guard._get_usage("github_models")
        usage.requests_today = 999
        result = guard.check("github_models", "test")
        assert result.decision == cg.CostDecision.SUGGEST_ALTERNATIVE
        assert result.alternative_provider is not None

    def test_metered_provider_over_rpm_limit(self):
        guard = cg.CostGuard()
        usage = guard._get_usage("github_models")
        usage.requests_this_minute = 999
        usage.minute_window_start = time.time()
        result = guard.check("github_models", "test")
        assert result.decision == cg.CostDecision.SUGGEST_ALTERNATIVE

    def test_paid_provider_requires_approval(self):
        guard = cg.CostGuard()
        result = guard.check("anthropic_api", "complex analysis")
        assert result.decision == cg.CostDecision.REQUIRE_APPROVAL
        assert result.requires_user_action is True
        assert result.estimated_cost_usd > 0

    def test_paid_provider_with_valid_approval(self):
        guard = cg.CostGuard()
        approval = guard.approve_task("anthropic_api", "test task")
        result = guard.check("anthropic_api", "test task")
        assert result.decision == cg.CostDecision.APPROVED
        assert result.approval_id == approval.approval_id

    def test_approval_marks_as_used(self):
        guard = cg.CostGuard()
        guard.approve_task("anthropic_api", "task 1")
        guard.check("anthropic_api", "task 1")
        # Second check should require approval again (first was consumed)
        result = guard.check("anthropic_api", "task 2")
        assert result.decision == cg.CostDecision.REQUIRE_APPROVAL

    def test_unknown_provider_treated_as_paid(self):
        guard = cg.CostGuard()
        result = guard.check("unknown_provider_xyz")
        assert result.decision == cg.CostDecision.REQUIRE_APPROVAL

    def test_estimate_cost_positive_for_paid(self):
        guard = cg.CostGuard()
        cost = guard._estimate_cost("anthropic_api", 1000)
        assert cost > 0

    def test_estimate_cost_zero_for_free(self):
        guard = cg.CostGuard()
        cost = guard._estimate_cost("ollama", 1000)
        assert cost == 0.0


# ═══════════════════════════════════════════════════════════════════════════════
# CostGuard — Approvals
# ═══════════════════════════════════════════════════════════════════════════════

class TestCostApprovals:
    def setup_method(self):
        cg.ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        for f in [cg.COST_STATE_FILE, cg.APPROVAL_LOG]:
            if f.exists():
                f.unlink()

    def test_approve_task_creates_approval(self):
        guard = cg.CostGuard()
        approval = guard.approve_task("anthropic_api", "test task", ttl_minutes=30)
        assert approval.approval_id.startswith("APPROVE-anthropic_api-")
        assert approval.provider == "anthropic_api"
        assert not approval.used

    def test_approval_expires(self):
        guard = cg.CostGuard()
        # Create expired approval
        now = datetime.now(timezone.utc)
        expired_approval = cg.CostApproval(
            approval_id="APPROVE-test-expired",
            provider="anthropic_api",
            task_description="test",
            estimated_cost_usd=0.001,
            approved_at=(now - timedelta(hours=2)).isoformat(),
            expires_at=(now - timedelta(hours=1)).isoformat(),
        )
        guard._approvals[expired_approval.approval_id] = expired_approval
        # Should not find the expired approval
        found = guard._find_valid_approval("anthropic_api")
        assert found is None

    def test_approval_log_written(self):
        guard = cg.CostGuard()
        guard.approve_task("openai_api", "test")
        assert cg.APPROVAL_LOG.exists()
        content = cg.APPROVAL_LOG.read_text(encoding="utf-8").strip()
        assert "openai_api" in content


# ═══════════════════════════════════════════════════════════════════════════════
# CostGuard — Routing Rewrite
# ═══════════════════════════════════════════════════════════════════════════════

class TestRoutingRewrite:
    def setup_method(self):
        cg.ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        if cg.COST_STATE_FILE.exists():
            cg.COST_STATE_FILE.unlink()

    def test_rewrite_puts_free_first(self):
        guard = cg.CostGuard()
        providers = ["anthropic_api", "copilot", "ollama", "vllm"]
        rewritten = guard.rewrite_routing(providers)
        # Free providers (ollama, vllm) should come before metered (copilot)
        # Paid (anthropic_api) should be excluded (requires approval)
        assert rewritten[0] in ("ollama", "vllm")
        assert "anthropic_api" not in rewritten

    def test_rewrite_excludes_unapproved_paid(self):
        guard = cg.CostGuard()
        providers = ["anthropic_api", "openai_api"]
        rewritten = guard.rewrite_routing(providers)
        assert len(rewritten) == 0  # Both are paid and unapproved

    def test_rewrite_includes_approved_paid(self):
        guard = cg.CostGuard()
        guard.approve_task("anthropic_api", "test")
        providers = ["ollama", "anthropic_api"]
        rewritten = guard.rewrite_routing(providers)
        assert "ollama" in rewritten
        assert "anthropic_api" in rewritten

    def test_rewrite_preserves_free_only_list(self):
        guard = cg.CostGuard()
        providers = ["ollama", "vllm", "foundry"]
        rewritten = guard.rewrite_routing(providers)
        assert set(rewritten) == {"ollama", "vllm", "foundry"}


# ═══════════════════════════════════════════════════════════════════════════════
# CostGuard — State Persistence
# ═══════════════════════════════════════════════════════════════════════════════

class TestStatePersistence:
    def setup_method(self):
        cg.ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        if cg.COST_STATE_FILE.exists():
            cg.COST_STATE_FILE.unlink()

    def test_state_save_and_load(self):
        guard1 = cg.CostGuard()
        guard1.check("copilot", "test")
        guard1._save_state()

        guard2 = cg.CostGuard()
        usage = guard2._get_usage("copilot")
        assert usage.requests_today >= 1

    def test_subscription_status(self):
        guard = cg.CostGuard()
        status = guard.get_subscription_status()
        assert "providers" in status
        assert "total_cost_today_usd" in status
        assert "ollama" in status["providers"]
        assert status["providers"]["ollama"]["cost_tier"] == "free"

    def test_get_free_providers(self):
        guard = cg.CostGuard()
        free = guard.get_free_providers()
        assert "ollama" in free
        assert "vllm" in free
        # Metered within limits should also be included
        assert "copilot" in free


# ═══════════════════════════════════════════════════════════════════════════════
# Free Alternatives
# ═══════════════════════════════════════════════════════════════════════════════

class TestFreeAlternatives:
    def test_alternatives_exist_for_paid_providers(self):
        for provider in ["anthropic_api", "openai_api", "azure_openai"]:
            assert provider in cg.FREE_ALTERNATIVES
            assert len(cg.FREE_ALTERNATIVES[provider]) > 0

    def test_suggest_free_alternative_returns_free_provider(self):
        guard = cg.CostGuard()
        alt = guard._suggest_free_alternative("anthropic_api")
        assert alt is not None
        # Should suggest a free alternative
        assert cg.PROVIDER_COSTS.get(alt) in (
            cg.ProviderCostTier.FREE,
            cg.ProviderCostTier.METERED,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Module-level
# ═══════════════════════════════════════════════════════════════════════════════

def test_module_imports():
    import importlib
    mod = importlib.import_module("slate.cost_guard")
    assert hasattr(mod, "CostGuard")
    assert hasattr(mod, "ProviderCostTier")
    assert hasattr(mod, "CostDecision")


def test_all_providers_have_cost_classification():
    """Every provider in PROVIDER_COSTS has a valid tier."""
    for provider, tier in cg.PROVIDER_COSTS.items():
        assert isinstance(tier, cg.ProviderCostTier), f"{provider} has invalid tier: {tier}"
