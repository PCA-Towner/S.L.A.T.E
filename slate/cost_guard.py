#!/usr/bin/env python3
# Modified: 2026-02-13T14:45:00Z | Author: COPILOT | Change: Initial cost guard — subscription enforcement, paid API gating, free-first routing
"""
SLATE Cost Guard — Subscription & Cost Enforcement
=====================================================
Central enforcement engine that prevents chargeable API access
without explicit per-task user permission.

Design principles:
1. FREE services are always preferred — paid services require opt-in
2. Subscription limits are tracked and enforced BEFORE the call, not after
3. Users are NEVER billed without explicit approval at task execution time
4. If the user is approaching limits, the system auto-routes to free alternatives

Architecture:
    ┌───────────────────────────────────────────────────────────┐
    │                      Cost Guard                           │
    │                                                           │
    │  Task Arrives → classify_cost(provider)                   │
    │                       │                                   │
    │            ┌──────────┼───────────┐                       │
    │            ▼          ▼           ▼                       │
    │         FREE       METERED     PAID                      │
    │         │          │           │                          │
    │         ▼          ▼           ▼                          │
    │      ALLOW     Check limits  REQUIRE_APPROVAL            │
    │                    │           │                          │
    │            ┌───────┤    user_approved()?                  │
    │            ▼       ▼         │   │                        │
    │         ALLOW   SUGGEST_ALT  Y   N                       │
    │                   (free)     │   │                        │
    │                             ALLOW DENY                    │
    └───────────────────────────────────────────────────────────┘

Provider cost classification:
    FREE:      ollama, vllm, lmstudio, foundry (local GPU — electricity only)
    METERED:   github_models (rate-limited but $0), copilot (subscription)
    PAID:      anthropic API (per-token), openai API (per-token)

Usage:
    python slate/cost_guard.py --status           # Subscription status
    python slate/cost_guard.py --check <provider> # Check if provider is allowed
    python slate/cost_guard.py --limits           # Show rate/subscription limits
    python slate/cost_guard.py --usage            # Current usage vs limits
    python slate/cost_guard.py --approve <task_id> # Pre-approve a paid task
    python slate/cost_guard.py --json             # JSON output
"""

import argparse
import json
import logging
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add workspace root to path
WORKSPACE_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(WORKSPACE_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

logger = logging.getLogger("slate.cost_guard")

# ═══════════════════════════════════════════════════════════════════════════════
# Configuration & Constants
# ═══════════════════════════════════════════════════════════════════════════════

ANALYTICS_DIR = WORKSPACE_ROOT / ".slate_analytics"
COST_STATE_FILE = ANALYTICS_DIR / "cost_guard_state.json"
APPROVAL_LOG = ANALYTICS_DIR / "cost_approvals.jsonl"
COST_AUDIT_LOG = ANALYTICS_DIR / "cost_audit.jsonl"


class ProviderCostTier(str, Enum):
    """Provider cost classification."""
    FREE = "free"          # Local GPU/CPU — electricity only ($0.00 API cost)
    METERED = "metered"    # Rate-limited or subscription-included (no per-token charge)
    PAID = "paid"          # Per-token or per-request charges


class CostDecision(str, Enum):
    """Cost guard decision for a task."""
    ALLOW_FREE = "allow_free"              # Provider is free — proceed immediately
    ALLOW_METERED = "allow_metered"        # Metered but within limits — proceed
    REQUIRE_APPROVAL = "require_approval"  # Paid provider — user must approve
    SUGGEST_ALTERNATIVE = "suggest_alt"    # Over limit — suggest free alternative
    DENY_OVER_LIMIT = "deny_over_limit"    # Hard deny — subscription exhausted
    APPROVED = "approved"                  # User previously approved this task


# Provider cost classification
# Modified: 2026-02-13T14:45:00Z | Author: COPILOT | Change: Classify all 7 SLATE providers + external APIs
PROVIDER_COSTS: Dict[str, ProviderCostTier] = {
    # LOCAL (FREE) — run on your hardware, no API charges
    "ollama": ProviderCostTier.FREE,
    "vllm": ProviderCostTier.FREE,
    "lmstudio": ProviderCostTier.FREE,
    "foundry": ProviderCostTier.FREE,

    # METERED — free but rate-limited or subscription-included
    "copilot": ProviderCostTier.METERED,
    "github_models": ProviderCostTier.METERED,

    # CLI tools that use local credentials (treat as metered — included in subscription)
    "claude_code": ProviderCostTier.METERED,
    "gemini": ProviderCostTier.METERED,

    # PAID — direct API with per-token charges (NOT used by default in SLATE)
    "anthropic_api": ProviderCostTier.PAID,
    "openai_api": ProviderCostTier.PAID,
    "azure_openai": ProviderCostTier.PAID,
}


# Subscription/rate limits per provider
# These are the FREE tier limits — exceeding them may incur charges
PROVIDER_LIMITS: Dict[str, Dict[str, Any]] = {
    "github_models": {
        "requests_per_minute": 15,
        "requests_per_day": 150,
        "input_tokens_per_request": 8000,
        "output_tokens_per_request": 4000,
        "embedding_input_per_request": 64000,
        "description": "GitHub Models free tier (rate-limited, no charges)",
    },
    "copilot": {
        "requests_per_minute": 60,
        "requests_per_day": 5000,
        "completions_per_month": 300000,
        "description": "GitHub Copilot subscription ($10-39/mo, included in sub)",
    },
    "claude_code": {
        "requests_per_minute": 30,
        "requests_per_day": 1000,
        "description": "Claude Code CLI (uses local Anthropic subscription/credits)",
    },
    "gemini": {
        "requests_per_minute": 15,
        "requests_per_day": 1500,
        "description": "Google Gemini CLI (free tier, rate-limited)",
    },
    "anthropic_api": {
        "cost_per_input_token": 0.000015,    # $15/MTok
        "cost_per_output_token": 0.000075,   # $75/MTok
        "description": "Anthropic API direct (paid per token — Claude Opus 4.6)",
    },
    "openai_api": {
        "cost_per_input_token": 0.00001,     # $10/MTok (GPT-4o)
        "cost_per_output_token": 0.00003,    # $30/MTok
        "description": "OpenAI API direct (paid per token)",
    },
}

# Free alternative routing: when a metered/paid provider is exhausted,
# route to these alternatives instead
FREE_ALTERNATIVES: Dict[str, List[str]] = {
    "anthropic_api": ["claude_code", "vllm", "ollama"],
    "openai_api": ["copilot", "vllm", "ollama"],
    "azure_openai": ["copilot", "vllm", "ollama"],
    "github_models": ["vllm", "ollama", "lmstudio"],
    "copilot": ["vllm", "ollama", "lmstudio"],
    "claude_code": ["vllm", "gemini", "ollama"],
    "gemini": ["vllm", "claude_code", "ollama"],
}


# ═══════════════════════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class CostCheckResult:
    """Result from a cost guard check."""
    decision: CostDecision
    provider: str
    cost_tier: ProviderCostTier
    estimated_cost_usd: float = 0.0
    reason: str = ""
    alternative_provider: Optional[str] = None
    subscription_usage: Optional[Dict[str, Any]] = None
    requires_user_action: bool = False
    approval_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["decision"] = self.decision.value
        d["cost_tier"] = self.cost_tier.value
        return d


@dataclass
class UsageTracker:
    """Tracks API usage against subscription limits."""
    provider: str
    requests_today: int = 0
    requests_this_minute: int = 0
    tokens_today: int = 0
    cost_today_usd: float = 0.0
    last_request_time: float = 0.0
    minute_window_start: float = 0.0
    day_start: str = ""
    approvals: List[str] = field(default_factory=list)  # Approved task IDs

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CostApproval:
    """Record of user approval for a paid API task."""
    approval_id: str
    provider: str
    task_description: str
    estimated_cost_usd: float
    approved_at: str
    expires_at: str  # Approval expires after 1 hour
    used: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ═══════════════════════════════════════════════════════════════════════════════
# Cost Guard Engine
# ═══════════════════════════════════════════════════════════════════════════════

class CostGuard:
    """
    Central cost enforcement engine.

    Prevents chargeable API access without explicit user permission.
    Tracks subscription usage and auto-routes to free alternatives.
    """

    def __init__(self):
        self._usage: Dict[str, UsageTracker] = {}
        self._approvals: Dict[str, CostApproval] = {}
        self._load_state()

    def check(self, provider: str, task_description: str = "",
              estimated_tokens: int = 1000) -> CostCheckResult:
        """
        Check whether a provider can be used for a task.

        This is the main entry point — called before every inference call.

        Args:
            provider: The provider to check (e.g., "ollama", "anthropic_api")
            task_description: What the task does (for audit trail)
            estimated_tokens: Estimated token usage (for cost calculation)

        Returns:
            CostCheckResult with decision and alternatives
        """
        cost_tier = PROVIDER_COSTS.get(provider, ProviderCostTier.PAID)

        # ── Step 1: FREE providers — always allowed ──────────────────────
        if cost_tier == ProviderCostTier.FREE:
            result = CostCheckResult(
                decision=CostDecision.ALLOW_FREE,
                provider=provider,
                cost_tier=cost_tier,
                estimated_cost_usd=0.0,
                reason="Local provider — no API charges",
            )
            self._log_audit(result, task_description)
            return result

        # ── Step 2: Check for existing approval (PAID only) ─────────────
        if cost_tier == ProviderCostTier.PAID:
            approval = self._find_valid_approval(provider)
            if approval:
                approval.used = True
                self._save_state()
                return CostCheckResult(
                    decision=CostDecision.APPROVED,
                    provider=provider,
                    cost_tier=cost_tier,
                    estimated_cost_usd=self._estimate_cost(provider, estimated_tokens),
                    reason=f"User-approved (approval: {approval.approval_id})",
                    approval_id=approval.approval_id,
                )

        # ── Step 3: METERED providers — check rate limits ────────────────
        if cost_tier == ProviderCostTier.METERED:
            usage = self._get_usage(provider)
            limits = PROVIDER_LIMITS.get(provider, {})

            # Check rate limits
            over_limit, limit_reason = self._check_rate_limits(usage, limits)

            if over_limit:
                # Suggest a free alternative
                alternative = self._suggest_free_alternative(provider)
                return CostCheckResult(
                    decision=CostDecision.SUGGEST_ALTERNATIVE,
                    provider=provider,
                    cost_tier=cost_tier,
                    reason=limit_reason,
                    alternative_provider=alternative,
                    subscription_usage=self._get_usage_summary(provider),
                )

            # Within limits — allow
            self._record_usage(provider, estimated_tokens)
            return CostCheckResult(
                decision=CostDecision.ALLOW_METERED,
                provider=provider,
                cost_tier=cost_tier,
                estimated_cost_usd=0.0,
                reason="Within subscription limits",
                subscription_usage=self._get_usage_summary(provider),
            )

        # ── Step 4: PAID providers — require user approval ───────────────
        if cost_tier == ProviderCostTier.PAID:
            estimated_cost = self._estimate_cost(provider, estimated_tokens)
            alternative = self._suggest_free_alternative(provider)

            return CostCheckResult(
                decision=CostDecision.REQUIRE_APPROVAL,
                provider=provider,
                cost_tier=cost_tier,
                estimated_cost_usd=estimated_cost,
                reason=f"Paid API — estimated cost: ${estimated_cost:.4f}. "
                       f"Free alternative available: {alternative}",
                alternative_provider=alternative,
                requires_user_action=True,
            )

        # Default: deny unknown providers
        return CostCheckResult(
            decision=CostDecision.DENY_OVER_LIMIT,
            provider=provider,
            cost_tier=cost_tier,
            reason="Unknown provider cost classification",
        )

    def approve_task(self, provider: str, task_description: str,
                     estimated_tokens: int = 1000,
                     ttl_minutes: int = 60) -> CostApproval:
        """
        User explicitly approves a paid API task.

        Creates a time-limited approval that the cost guard will honor.
        Approvals expire after TTL to prevent stale blanket permissions.

        Args:
            provider: The paid provider being approved
            task_description: What the task does
            estimated_tokens: Expected token usage
            ttl_minutes: How long the approval lasts (default: 60 min)

        Returns:
            CostApproval record
        """
        now = datetime.now(timezone.utc)
        approval = CostApproval(
            approval_id=f"APPROVE-{provider}-{now.strftime('%Y%m%d%H%M%S')}",
            provider=provider,
            task_description=task_description[:500],
            estimated_cost_usd=self._estimate_cost(provider, estimated_tokens),
            approved_at=now.isoformat(),
            expires_at=(now + timedelta(minutes=ttl_minutes)).isoformat(),
        )

        self._approvals[approval.approval_id] = approval
        self._save_state()

        # Audit log
        self._log_approval(approval)

        logger.info(f"Cost approval created: {approval.approval_id} "
                    f"for {provider} (expires in {ttl_minutes}min)")

        return approval

    def get_subscription_status(self) -> Dict[str, Any]:
        """Get comprehensive subscription and usage status."""
        status = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "providers": {},
            "active_approvals": 0,
            "total_cost_today_usd": 0.0,
        }

        for provider, cost_tier in PROVIDER_COSTS.items():
            provider_info = {
                "cost_tier": cost_tier.value,
                "limits": PROVIDER_LIMITS.get(provider, {}),
            }

            if provider in self._usage:
                usage = self._usage[provider]
                provider_info["usage"] = {
                    "requests_today": usage.requests_today,
                    "tokens_today": usage.tokens_today,
                    "cost_today_usd": round(usage.cost_today_usd, 6),
                }
                status["total_cost_today_usd"] += usage.cost_today_usd

            status["providers"][provider] = provider_info

        # Count active approvals
        now = datetime.now(timezone.utc)
        for approval in self._approvals.values():
            try:
                expires = datetime.fromisoformat(approval.expires_at)
                if expires > now and not approval.used:
                    status["active_approvals"] += 1
            except Exception:
                pass

        status["total_cost_today_usd"] = round(status["total_cost_today_usd"], 6)
        return status

    def get_free_providers(self) -> List[str]:
        """List all providers that are free to use right now."""
        free = []
        for provider, tier in PROVIDER_COSTS.items():
            if tier == ProviderCostTier.FREE:
                free.append(provider)
            elif tier == ProviderCostTier.METERED:
                usage = self._get_usage(provider)
                limits = PROVIDER_LIMITS.get(provider, {})
                over, _ = self._check_rate_limits(usage, limits)
                if not over:
                    free.append(provider)
        return free

    def rewrite_routing(self, provider_list: List[str],
                        task_description: str = "",
                        auto_approve_free: bool = True) -> List[str]:
        """
        Rewrite a provider priority list, moving paid providers to the end
        and removing those that exceed limits.

        This is designed to be called by unified_ai_backend.route_task()
        to enforce cost-awareness in the routing pipeline.

        Args:
            provider_list: Original provider priority list
            task_description: For cost check context
            auto_approve_free: If True, free providers are always included

        Returns:
            Rewritten provider list (free first, metered within limits, paid last)
        """
        free_providers = []
        metered_ok = []
        metered_over = []
        paid_approved = []
        paid_blocked = []

        for provider in provider_list:
            result = self.check(provider, task_description)

            if result.decision == CostDecision.ALLOW_FREE:
                free_providers.append(provider)
            elif result.decision == CostDecision.ALLOW_METERED:
                metered_ok.append(provider)
            elif result.decision == CostDecision.SUGGEST_ALTERNATIVE:
                metered_over.append(provider)
            elif result.decision in (CostDecision.APPROVED,):
                paid_approved.append(provider)
            elif result.decision == CostDecision.REQUIRE_APPROVAL:
                paid_blocked.append(provider)
            # DENY_OVER_LIMIT — excluded entirely

        # Reorder: free → metered (within limits) → paid (approved) → metered (over limit)
        # Paid (unapproved) are EXCLUDED — they require explicit user approval
        rewritten = free_providers + metered_ok + paid_approved + metered_over

        if not rewritten and paid_blocked:
            # All free options exhausted — log warning, include paid as last resort
            # but they will still trigger REQUIRE_APPROVAL on each call
            logger.warning(
                f"Cost guard: All free providers exhausted. "
                f"Paid providers available but require approval: {paid_blocked}"
            )

        return rewritten

    def _get_usage_summary(self, provider: str) -> Dict[str, Any]:
        """Get usage summary for a provider (for inclusion in check results)."""
        usage = self._get_usage(provider)
        limits = PROVIDER_LIMITS.get(provider, {})
        return {
            "requests_today": usage.requests_today,
            "requests_this_minute": usage.requests_this_minute,
            "tokens_today": usage.tokens_today,
            "cost_today_usd": round(usage.cost_today_usd, 6),
            "daily_limit": limits.get("requests_per_day", 0),
            "rpm_limit": limits.get("requests_per_minute", 0),
        }

    # ── Internal Methods ─────────────────────────────────────────────────

    def _get_usage(self, provider: str) -> UsageTracker:
        """Get or create usage tracker for a provider."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        if provider not in self._usage:
            self._usage[provider] = UsageTracker(
                provider=provider,
                day_start=today,
            )
        else:
            # Reset if new day
            tracker = self._usage[provider]
            if tracker.day_start != today:
                tracker.requests_today = 0
                tracker.tokens_today = 0
                tracker.cost_today_usd = 0.0
                tracker.day_start = today
                tracker.approvals = []

        return self._usage[provider]

    def _check_rate_limits(self, usage: UsageTracker,
                           limits: Dict[str, Any]) -> tuple:
        """Check if usage exceeds rate limits. Returns (over_limit, reason)."""
        now = time.time()

        # Check per-minute rate
        rpm_limit = limits.get("requests_per_minute", 0)
        if rpm_limit > 0:
            # Reset minute window if >60s has passed
            if now - usage.minute_window_start > 60:
                usage.requests_this_minute = 0
                usage.minute_window_start = now

            if usage.requests_this_minute >= rpm_limit:
                return True, f"Rate limit: {usage.requests_this_minute}/{rpm_limit} RPM"

        # Check per-day rate
        rpd_limit = limits.get("requests_per_day", 0)
        if rpd_limit > 0:
            if usage.requests_today >= rpd_limit:
                return True, f"Daily limit: {usage.requests_today}/{rpd_limit} RPD"

        return False, ""

    def _record_usage(self, provider: str, tokens: int = 0):
        """Record usage for a provider."""
        usage = self._get_usage(provider)
        usage.requests_today += 1
        usage.requests_this_minute += 1
        usage.tokens_today += tokens
        usage.last_request_time = time.time()

        # Calculate cost for paid providers
        limits = PROVIDER_LIMITS.get(provider, {})
        cost_per_token = limits.get("cost_per_output_token", 0)
        if cost_per_token > 0:
            usage.cost_today_usd += tokens * cost_per_token

        self._save_state()

    def _estimate_cost(self, provider: str, tokens: int) -> float:
        """Estimate cost for a given number of tokens."""
        limits = PROVIDER_LIMITS.get(provider, {})
        input_cost = limits.get("cost_per_input_token", 0) * (tokens * 0.4)  # ~40% input
        output_cost = limits.get("cost_per_output_token", 0) * (tokens * 0.6)  # ~60% output
        return round(input_cost + output_cost, 6)

    def _suggest_free_alternative(self, provider: str) -> Optional[str]:
        """Suggest a free alternative for a provider."""
        alternatives = FREE_ALTERNATIVES.get(provider, [])
        for alt in alternatives:
            alt_tier = PROVIDER_COSTS.get(alt, ProviderCostTier.PAID)
            if alt_tier == ProviderCostTier.FREE:
                return alt
        return alternatives[0] if alternatives else None

    def _find_valid_approval(self, provider: str) -> Optional[CostApproval]:
        """Find an unused, non-expired approval for a provider."""
        now = datetime.now(timezone.utc)
        for approval in self._approvals.values():
            if (approval.provider == provider
                    and not approval.used):
                try:
                    expires = datetime.fromisoformat(approval.expires_at)
                    if expires > now:
                        return approval
                except Exception:
                    continue
        return None

    def _load_state(self):
        """Load cost guard state from disk."""
        if COST_STATE_FILE.exists():
            try:
                data = json.loads(COST_STATE_FILE.read_text(encoding="utf-8"))

                # Load usage trackers
                for provider, usage_data in data.get("usage", {}).items():
                    self._usage[provider] = UsageTracker(**usage_data)

                # Load approvals
                for aid, approval_data in data.get("approvals", {}).items():
                    self._approvals[aid] = CostApproval(**approval_data)

            except Exception as e:
                logger.warning(f"Cost guard state load failed: {e}")

    def _save_state(self):
        """Save cost guard state to disk."""
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            data = {
                "usage": {p: u.to_dict() for p, u in self._usage.items()},
                "approvals": {a: ap.to_dict() for a, ap in self._approvals.items()},
                "last_saved": datetime.now(timezone.utc).isoformat(),
            }
            with open(COST_STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Cost guard state save failed: {e}")

    def _log_approval(self, approval: CostApproval):
        """Append approval to audit log."""
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with open(APPROVAL_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(approval.to_dict(), separators=(",", ":")) + "\n")
        except Exception as e:
            logger.error(f"Approval log failed: {e}")

    def _log_audit(self, decision: CostCheckResult, task_desc: str):
        """Append cost decision to audit log."""
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "provider": decision.provider,
                "decision": decision.decision.value,
                "cost_tier": decision.cost_tier.value,
                "estimated_cost": decision.estimated_cost_usd,
                "task": task_desc[:200],
            }
            with open(COST_AUDIT_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, separators=(",", ":")) + "\n")
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """CLI: slate cost-guard [--status|--check|--limits|--usage|--approve]"""
    parser = argparse.ArgumentParser(description="SLATE Cost Guard — Subscription Enforcement")
    parser.add_argument("--status", action="store_true", help="Subscription status")
    parser.add_argument("--check", type=str, metavar="PROVIDER",
                        help="Check if a provider is allowed")
    parser.add_argument("--limits", action="store_true", help="Show rate/subscription limits")
    parser.add_argument("--usage", action="store_true", help="Current usage vs limits")
    parser.add_argument("--approve", type=str, metavar="PROVIDER",
                        help="Pre-approve a paid provider for one task")
    parser.add_argument("--task", type=str, default="general inference",
                        help="Task description (for --approve/--check)")
    parser.add_argument("--tokens", type=int, default=1000,
                        help="Estimated tokens (for --approve/--check)")
    parser.add_argument("--free-only", action="store_true",
                        help="List only free providers")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    guard = CostGuard()

    if args.status:
        status = guard.get_subscription_status()
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            _print_status(status)

    elif args.check:
        result = guard.check(args.check, args.task, args.tokens)
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            _print_check_result(result)

    elif args.limits:
        if args.json:
            print(json.dumps(PROVIDER_LIMITS, indent=2))
        else:
            _print_limits()

    elif args.usage:
        status = guard.get_subscription_status()
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            _print_usage(status)

    elif args.approve:
        approval = guard.approve_task(
            provider=args.approve,
            task_description=args.task,
            estimated_tokens=args.tokens,
        )
        if args.json:
            print(json.dumps(approval.to_dict(), indent=2))
        else:
            print(f"\n  ✅ Approval Created")
            print(f"  ID:       {approval.approval_id}")
            print(f"  Provider: {approval.provider}")
            print(f"  Cost:     ${approval.estimated_cost_usd:.4f}")
            print(f"  Expires:  {approval.expires_at[:19]}")
            print(f"  Task:     {approval.task_description[:80]}")
            print()

    elif args.free_only:
        free = guard.get_free_providers()
        if args.json:
            print(json.dumps(free))
        else:
            print(f"\n  Free providers available now: {', '.join(free)}")
            print()

    else:
        parser.print_help()


def _print_status(status: Dict[str, Any]):
    """Pretty-print subscription status."""
    print(f"\n  💰 SLATE Cost Guard — Subscription Status")
    print(f"  {'─' * 60}")
    print(f"  Total cost today: ${status.get('total_cost_today_usd', 0):.4f}")
    print(f"  Active approvals: {status.get('active_approvals', 0)}")
    print()

    print(f"  {'Provider':20s} {'Tier':10s} {'Requests':>10s} {'Tokens':>10s} {'Cost':>10s}")
    print(f"  {'─' * 60}")

    for provider, info in status.get("providers", {}).items():
        tier = info.get("cost_tier", "?")
        usage = info.get("usage", {})
        reqs = usage.get("requests_today", 0)
        tokens = usage.get("tokens_today", 0)
        cost = usage.get("cost_today_usd", 0)

        tier_icon = "🟢" if tier == "free" else "🟡" if tier == "metered" else "🔴"
        print(f"  {tier_icon} {provider:18s} {tier:10s} {reqs:>10d} {tokens:>10d} ${cost:>8.4f}")

    print()


def _print_check_result(result: CostCheckResult):
    """Pretty-print a cost check result."""
    icons = {
        CostDecision.ALLOW_FREE: "✅",
        CostDecision.ALLOW_METERED: "✅",
        CostDecision.APPROVED: "🔑",
        CostDecision.SUGGEST_ALTERNATIVE: "⚠️",
        CostDecision.REQUIRE_APPROVAL: "🔐",
        CostDecision.DENY_OVER_LIMIT: "❌",
    }
    icon = icons.get(result.decision, "❓")

    print(f"\n  {icon} Cost Check: {result.provider}")
    print(f"  Decision: {result.decision.value}")
    print(f"  Tier:     {result.cost_tier.value}")
    print(f"  Reason:   {result.reason}")
    if result.estimated_cost_usd > 0:
        print(f"  Est Cost: ${result.estimated_cost_usd:.4f}")
    if result.alternative_provider:
        print(f"  Alt:      {result.alternative_provider} (free)")
    if result.requires_user_action:
        print(f"\n  ⚡ Action required: Run --approve {result.provider} to proceed")
    print()


def _print_limits():
    """Pretty-print provider limits."""
    print(f"\n  📋 SLATE Provider Limits")
    print(f"  {'─' * 65}")

    for provider, limits in PROVIDER_LIMITS.items():
        tier = PROVIDER_COSTS.get(provider, ProviderCostTier.PAID)
        print(f"\n  {provider} ({tier.value}):")
        print(f"    {limits.get('description', 'No description')}")

        if "requests_per_minute" in limits:
            print(f"    RPM:  {limits['requests_per_minute']}")
        if "requests_per_day" in limits:
            print(f"    RPD:  {limits['requests_per_day']}")
        if "cost_per_input_token" in limits:
            print(f"    Cost: ${limits['cost_per_input_token'] * 1_000_000:.2f}/MTok in, "
                  f"${limits['cost_per_output_token'] * 1_000_000:.2f}/MTok out")
    print()


def _print_usage(status: Dict[str, Any]):
    """Pretty-print usage vs limits."""
    print(f"\n  📊 SLATE Usage vs Limits")
    print(f"  {'─' * 70}")
    print(f"  {'Provider':20s} {'Reqs/Day':>12s} {'Limit':>8s} {'Status':>8s}")
    print(f"  {'─' * 70}")

    for provider, info in status.get("providers", {}).items():
        usage = info.get("usage", {})
        limits = info.get("limits", {})
        reqs = usage.get("requests_today", 0)
        rpd = limits.get("requests_per_day", 0)

        if rpd > 0:
            pct = (reqs / rpd) * 100
            bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
            status_str = f"{pct:.0f}%"
            print(f"  {provider:20s} {reqs:>8d}/{rpd:<8d} {bar} {status_str}")
        elif info.get("cost_tier") == "free":
            print(f"  {provider:20s} {'unlimited':>20s} {'✅':>8s}")

    print()


if __name__ == "__main__":
    main()
