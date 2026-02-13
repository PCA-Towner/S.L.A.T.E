# CELL: slate_analytics [python]
# Modified: 2026-02-09T17:40:00-05:00 | Author: Gemini (Antigravity) | Change: v3.0.0-stable analytics system (Spec 026)
# AI Note: When modifying, add a comment with the current date, time, and a 'Gemini' marker.
"""
SLATE Analytics & Cost Transparency System
============================================
Modified: 2026-02-09T17:40:00-05:00 | Author: Gemini (Antigravity)

Spec 026 implementation. Tracks:
  - Token usage across all AI providers (Anthropic, Ollama, OpenAI, GitHub Copilot)
  - Request volume and latency metrics
  - Billing costs per provider with running totals
  - Development system specifications
  - Resource usage (GPU, CPU, RAM)

Usage:
    python slate/slate_analytics.py --summary       # Quick summary
    python slate/slate_analytics.py --costs         # Cost breakdown
    python slate/slate_analytics.py --system-specs  # Dev system specs
    python slate/slate_analytics.py --record-tokens <provider> <input> <output> [--cost <usd>]
"""

import logging
import argparse
import subprocess
from datetime import datetime, timezone, date
from pathlib import Path
from typing import Any
import json

# ── Constants ────────────────────────────────────────────────────────────────

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
ANALYTICS_DIR = WORKSPACE_ROOT / ".slate_analytics"
DAILY_FILE = ANALYTICS_DIR / f"analytics_{date.today().isoformat()}.json"
SUMMARY_FILE = ANALYTICS_DIR / "summary.json"
SYSTEM_SPECS_FILE = ANALYTICS_DIR / "development_system.json"
VERSION = "3.0.0-stable"

# ── Development System Reference (Spec 026 §2) ──────────────────────────────

DEVELOPMENT_SYSTEM = {
    "label": "SLATE v3.0.0-stable Development Reference System",
    "hardware": {
        "cpu": {
            "model": "Intel Core Ultra 9 285K",
            "cores": 24,
            "threads": 24,
            "base_clock_mhz": 3700,
            "architecture": "Arrow Lake",
        },
        "gpu": [
            {
                "index": 0,
                "model": "NVIDIA GeForce RTX 5070 Ti",
                "vram_gb": 16,
                "vram_type": "GDDR7",
                "pcie": "Gen5 x8",
                "driver": "581.42",
                "architecture": "Blackwell",
            },
            {
                "index": 1,
                "model": "NVIDIA GeForce RTX 5070 Ti",
                "vram_gb": 16,
                "vram_type": "GDDR7",
                "pcie": "Gen5 x8",
                "driver": "581.42",
                "architecture": "Blackwell",
            },
        ],
        "total_vram_gb": 32,
        "ram": {
            "total_gb": 64,
            "type": "DDR5-6000",
            "speed_mts": 6333,
            "sticks": 4,
            "stick_size_gb": 16,
            "manufacturer": "Team Group Inc",
            "part_number": "UD5-6000",
        },
        "motherboard": {
            "manufacturer": "ASUS",
            "model": "ProArt Z890-CREATOR WIFI",
            "chipset": "Z890",
        },
        "storage": [
            {
                "model": "WD_BLACK SN850X",
                "capacity_gb": 1000,
                "type": "NVMe",
                "role": "Primary OS + Development",
            },
            {
                "model": "Samsung T7 Shield",
                "capacity_gb": 2000,
                "type": "External USB-C SSD",
                "role": "Backup + Large Models",
            },
        ],
    },
    "software": {
        "os": "Windows 11 (Build 26200)",
        "wsl": "WSL2 (Ubuntu)",
        "python": "3.11.x",
        "cuda": "12.8",
        "docker": "Docker Desktop + K3s",
        "ollama": "Latest (dual-GPU load balancing)",
        "node": "22.x LTS",
        "vscode": "Latest + SLATE Copilot Extension v5.3.0",
    },
    "recommended_ai": {
        "primary_agent": {
            "model": "Claude Opus 4.6",
            "provider": "Anthropic",
            "rationale": "Best-in-class reasoning, code generation, and multi-step planning. Recommended for professional systems development.",
        },
        "local_inference": {
            "provider": "Ollama",
            "models": ["slate-fast", "slate-coder", "slate-planner"],
            "rationale": "Zero-cost local AI for routine tasks, privacy-first",
        },
        "code_completion": {
            "provider": "GitHub Copilot",
            "rationale": "Real-time inline completions integrated with VS Code",
        },
    },
}

# ── Cost Rates (Spec 026 §4.2) ──────────────────────────────────────────────

COST_RATES = {
    "anthropic": {
        "claude-opus-4.6": {
            "input_per_mtok": 15.00,
            "output_per_mtok": 75.00,
            "cache_read_per_mtok": 1.50,
            "cache_write_per_mtok": 3.75,
        },
        "claude-sonnet-4": {
            "input_per_mtok": 3.00,
            "output_per_mtok": 15.00,
            "cache_read_per_mtok": 0.30,
            "cache_write_per_mtok": 3.75,
        },
    },
    "openai": {
        "gpt-4o": {
            "input_per_mtok": 2.50,
            "output_per_mtok": 10.00,
        },
    },
    "ollama": {
        "_all": {
            "input_per_mtok": 0.00,
            "output_per_mtok": 0.00,
            "note": "Local inference — $0 API cost",
        },
    },
    "github_copilot": {
        "individual": {"monthly": 10.00},
        "business": {"monthly": 19.00},
        "enterprise": {"monthly": 39.00},
    },
    "infrastructure": {
        "compute_per_hour": 0.22,
        "note": "Estimated electricity + hardware amortization for dual-GPU workstation",
    },
}

# ── Analytics Data ───────────────────────────────────────────────────────────

def _default_daily() -> dict[str, Any]:
    """Create a default daily analytics record."""
    return {
        "date": date.today().isoformat(),
        "version": VERSION,
        "providers": {
            "anthropic": {
                "models": {},
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cache_read_tokens": 0,
                "total_cache_write_tokens": 0,
                "total_cost_usd": 0.0,
            },
            "ollama": {
                "models": {},
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            },
            "openai": {
                "models": {},
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            },
            "github_copilot": {
                "completions": 0,
                "chat_turns": 0,
                "cost_usd": 0.0,
                "billing_type": "subscription",
            },
        },
        "totals": {
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_tokens": 0,
            "total_cost_usd": 0.0,
            "local_tokens": 0,
            "cloud_tokens": 0,
            "local_percentage": 100.0,
        },
        "requests": {
            "total": 0,
            "by_endpoint": {},
        },
        "infrastructure": {
            "compute_hours": 0.0,
            "compute_cost_usd": 0.0,
        },
    }

def load_daily() -> dict[str, Any]:
    """Load today's analytics record."""
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    if DAILY_FILE.exists():
        try:
            return json.loads(DAILY_FILE.read_text(encoding="utf-8"))
        except Exception:
            logging.debug("Suppressed exception", exc_info=True)
    return _default_daily()

def save_daily(data: dict[str, Any]) -> None:
    """Save today's analytics record."""
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    DAILY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

# Modified: 2026-02-11T06:00:00Z | Author: COPILOT | Change: Add SAT traffic analytics — page_view, consent, analyze, copy events
def record_sat_event(
    event_type: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record a SLATE Analysis Token (SAT) traffic event.

    Events: page_view, consent, decline, analyze, copy_token, copy_report, restart
    All data stays local. No telemetry leaves the system.
    """
    data = load_daily()

    if "sat_traffic" not in data:
        data["sat_traffic"] = {
            "page_views": 0,
            "consents": 0,
            "declines": 0,
            "analyses_completed": 0,
            "tokens_copied": 0,
            "reports_copied": 0,
            "restarts": 0,
            "events": [],
            "scores": {
                "user_avg": [],
                "slate_avg": [],
            },
        }

    sat = data["sat_traffic"]
    timestamp = datetime.now(timezone.utc).isoformat()

    event_map = {
        "page_view": "page_views",
        "consent": "consents",
        "decline": "declines",
        "analyze": "analyses_completed",
        "copy_token": "tokens_copied",
        "copy_report": "reports_copied",
        "restart": "restarts",
    }

    counter_key = event_map.get(event_type)
    if counter_key:
        sat[counter_key] = sat.get(counter_key, 0) + 1

    # Record score data from analysis completions
    if event_type == "analyze" and metadata:
        user_score = metadata.get("user_score")
        slate_score = metadata.get("slate_score")
        if user_score is not None:
            sat["scores"]["user_avg"].append(user_score)
        if slate_score is not None:
            sat["scores"]["slate_avg"].append(slate_score)

    # Append event to log (keep last 100 events per day)
    event_entry = {
        "type": event_type,
        "timestamp": timestamp,
    }
    if metadata:
        event_entry["metadata"] = metadata
    sat["events"] = sat.get("events", [])[-99:] + [event_entry]

    save_daily(data)
    return data

def get_sat_summary() -> dict[str, Any]:
    """Get SAT traffic summary across all days."""
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    all_days = sorted(ANALYTICS_DIR.glob("analytics_*.json"))

    summary = {
        "total_page_views": 0,
        "total_consents": 0,
        "total_declines": 0,
        "total_analyses": 0,
        "total_tokens_copied": 0,
        "total_reports_copied": 0,
        "consent_rate_pct": 0.0,
        "completion_rate_pct": 0.0,
        "avg_user_score": 0.0,
        "avg_slate_score": 0.0,
        "daily_views": [],
    }

    all_user_scores = []
    all_slate_scores = []

    for f in all_days:
        try:
            day = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue

        sat = day.get("sat_traffic", {})
        if not sat:
            continue

        pv = sat.get("page_views", 0)
        summary["total_page_views"] += pv
        summary["total_consents"] += sat.get("consents", 0)
        summary["total_declines"] += sat.get("declines", 0)
        summary["total_analyses"] += sat.get("analyses_completed", 0)
        summary["total_tokens_copied"] += sat.get("tokens_copied", 0)
        summary["total_reports_copied"] += sat.get("reports_copied", 0)

        scores = sat.get("scores", {})
        all_user_scores.extend(scores.get("user_avg", []))
        all_slate_scores.extend(scores.get("slate_avg", []))

        if pv > 0:
            summary["daily_views"].append({
                "date": day.get("date", ""),
                "views": pv,
                "analyses": sat.get("analyses_completed", 0),
            })

    # Compute rates
    total_interactions = summary["total_consents"] + summary["total_declines"]
    if total_interactions > 0:
        summary["consent_rate_pct"] = round(
            summary["total_consents"] / total_interactions * 100, 1
        )
    if summary["total_consents"] > 0:
        summary["completion_rate_pct"] = round(
            summary["total_analyses"] / summary["total_consents"] * 100, 1
        )
    if all_user_scores:
        summary["avg_user_score"] = round(sum(all_user_scores) / len(all_user_scores), 1)
    if all_slate_scores:
        summary["avg_slate_score"] = round(sum(all_slate_scores) / len(all_slate_scores), 1)

    return summary

def record_tokens(
    provider: str,
    input_tokens: int,
    output_tokens: int,
    model: str = "unknown",
    cost_usd: float | None = None,
    cache_read: int = 0,
    cache_write: int = 0,
) -> dict[str, Any]:
    """Record token usage for a provider."""
    data = load_daily()

    if provider not in data["providers"]:
        data["providers"][provider] = {
            "models": {},
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_cost_usd": 0.0,
        }

    prov = data["providers"][provider]

    # Per-model tracking
    if "models" not in prov:
        prov["models"] = {}
    if model not in prov["models"]:
        prov["models"][model] = {
            "input_tokens": 0,
            "output_tokens": 0,
            "requests": 0,
            "cost_usd": 0.0,
        }

    prov["models"][model]["input_tokens"] += input_tokens
    prov["models"][model]["output_tokens"] += output_tokens
    prov["models"][model]["requests"] += 1

    prov["total_input_tokens"] = prov.get("total_input_tokens", 0) + input_tokens
    prov["total_output_tokens"] = prov.get("total_output_tokens", 0) + output_tokens

    # Calculate cost
    if cost_usd is not None:
        actual_cost = cost_usd
    else:
        actual_cost = _estimate_cost(provider, model, input_tokens, output_tokens, cache_read, cache_write)

    prov["models"][model]["cost_usd"] = round(prov["models"][model].get("cost_usd", 0) + actual_cost, 6)
    prov["total_cost_usd"] = round(prov.get("total_cost_usd", 0) + actual_cost, 6)

    # Cache tokens (Anthropic)
    if cache_read or cache_write:
        prov["total_cache_read_tokens"] = prov.get("total_cache_read_tokens", 0) + cache_read
        prov["total_cache_write_tokens"] = prov.get("total_cache_write_tokens", 0) + cache_write

    # Update totals
    totals = data["totals"]
    totals["total_input_tokens"] += input_tokens
    totals["total_output_tokens"] += output_tokens
    totals["total_tokens"] = totals["total_input_tokens"] + totals["total_output_tokens"]
    totals["total_cost_usd"] = round(totals.get("total_cost_usd", 0) + actual_cost, 6)

    if provider == "ollama":
        totals["local_tokens"] += input_tokens + output_tokens
    else:
        totals["cloud_tokens"] = totals.get("cloud_tokens", 0) + input_tokens + output_tokens

    total_all = totals["local_tokens"] + totals.get("cloud_tokens", 0)
    totals["local_percentage"] = round(
        (totals["local_tokens"] / total_all * 100) if total_all > 0 else 100.0, 1
    )

    data["requests"]["total"] = data["requests"].get("total", 0) + 1

    save_daily(data)
    return data

def _estimate_cost(
    provider: str, model: str,
    input_tokens: int, output_tokens: int,
    cache_read: int = 0, cache_write: int = 0,
) -> float:
    """Estimate cost based on published rates."""
    rates = COST_RATES.get(provider, {})
    model_rates = rates.get(model) or rates.get("_all")
    if not model_rates:
        return 0.0

    cost = 0.0
    input_rate = model_rates.get("input_per_mtok", 0)
    output_rate = model_rates.get("output_per_mtok", 0)
    cost += (input_tokens / 1_000_000) * input_rate
    cost += (output_tokens / 1_000_000) * output_rate

    if cache_read:
        cost += (cache_read / 1_000_000) * model_rates.get("cache_read_per_mtok", 0)
    if cache_write:
        cost += (cache_write / 1_000_000) * model_rates.get("cache_write_per_mtok", 0)

    return round(cost, 6)

# ── Summary & Reporting ──────────────────────────────────────────────────────

def get_summary() -> dict[str, Any]:
    """Get analytics summary across all days."""
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    all_days = sorted(ANALYTICS_DIR.glob("analytics_*.json"))

    summary = {
        "version": VERSION,
        "generated": datetime.now(timezone.utc).isoformat(),
        "development_system": DEVELOPMENT_SYSTEM["label"],
        "period": {
            "start": None,
            "end": None,
            "days": 0,
        },
        "totals": {
            "total_tokens": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_cost_usd": 0.0,
            "local_tokens": 0,
            "cloud_tokens": 0,
            "local_percentage": 100.0,
            "total_requests": 0,
        },
        "by_provider": {},
        "daily_costs": [],
    }

    for f in all_days:
        try:
            day = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue

        day_date = day.get("date", "")
        if not summary["period"]["start"]:
            summary["period"]["start"] = day_date
        summary["period"]["end"] = day_date
        summary["period"]["days"] += 1

        dt = day.get("totals", {})
        summary["totals"]["total_tokens"] += dt.get("total_tokens", 0)
        summary["totals"]["total_input_tokens"] += dt.get("total_input_tokens", 0)
        summary["totals"]["total_output_tokens"] += dt.get("total_output_tokens", 0)
        summary["totals"]["total_cost_usd"] = round(
            summary["totals"]["total_cost_usd"] + dt.get("total_cost_usd", 0), 6
        )
        summary["totals"]["local_tokens"] += dt.get("local_tokens", 0)
        summary["totals"]["cloud_tokens"] += dt.get("cloud_tokens", 0)
        summary["totals"]["total_requests"] += day.get("requests", {}).get("total", 0)

        # Per provider
        for prov_name, prov_data in day.get("providers", {}).items():
            if prov_name not in summary["by_provider"]:
                summary["by_provider"][prov_name] = {
                    "total_tokens": 0,
                    "total_cost_usd": 0.0,
                    "requests": 0,
                }
            bp = summary["by_provider"][prov_name]
            bp["total_tokens"] += prov_data.get("total_input_tokens", 0) + prov_data.get("total_output_tokens", 0)
            bp["total_cost_usd"] = round(bp["total_cost_usd"] + prov_data.get("total_cost_usd", 0), 6)

        # Daily cost entry
        summary["daily_costs"].append({
            "date": day_date,
            "cost_usd": dt.get("total_cost_usd", 0),
            "tokens": dt.get("total_tokens", 0),
        })

    # Compute local percentage
    total_all = summary["totals"]["local_tokens"] + summary["totals"]["cloud_tokens"]
    summary["totals"]["local_percentage"] = round(
        (summary["totals"]["local_tokens"] / total_all * 100) if total_all > 0 else 100.0, 1
    )

    # Save summary
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary

def get_system_specs() -> dict[str, Any]:
    """Get development system specifications with live GPU status."""
    specs = dict(DEVELOPMENT_SYSTEM)

    # Add live GPU utilization if available
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            gpus_live = []
            for line in r.stdout.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    gpus_live.append({
                        "utilization_pct": int(parts[0]),
                        "vram_used_mb": int(parts[1]),
                        "vram_total_mb": int(parts[2]),
                        "temp_c": int(parts[3]),
                    })
            specs["live_gpu_status"] = gpus_live
    except Exception:
        logging.debug("Suppressed exception", exc_info=True)
    return specs

def get_analytics_data() -> dict[str, Any]:
    """Get full analytics data for dashboard/API consumption."""
    return {
        "today": load_daily(),
        "summary": get_summary(),
        "system": get_system_specs(),
        "cost_rates": COST_RATES,
        "sat_traffic": get_sat_summary(),
        "compression": get_compression_stats(),
    }

# Modified: 2026-02-11T07:12:00-05:00 | Author: Gemini (Antigravity) | Change: Compression analytics tracking
# Other AIs: include your own timestamp when modifying this file.

def record_compression(
    original_tokens: int,
    compressed_tokens: int,
    strategy: str,
    reduction_pct: float,
) -> None:
    """Record prompt compression savings.

    Called from the inference path whenever a prompt is compressed
    before being sent to an LLM.
    """
    data = load_daily()

    if "compression" not in data:
        data["compression"] = {
            "total_compressions": 0,
            "total_original_tokens": 0,
            "total_compressed_tokens": 0,
            "total_tokens_saved": 0,
            "avg_reduction_pct": 0.0,
            "strategies_used": {},
        }

    c = data["compression"]
    tokens_saved = original_tokens - compressed_tokens
    c["total_compressions"] += 1
    c["total_original_tokens"] += original_tokens
    c["total_compressed_tokens"] += compressed_tokens
    c["total_tokens_saved"] += tokens_saved

    # Running average reduction
    n = c["total_compressions"]
    c["avg_reduction_pct"] = round(
        ((c["avg_reduction_pct"] * (n - 1)) + reduction_pct) / n, 1
    )

    # Strategy usage counts
    c["strategies_used"][strategy] = c["strategies_used"].get(strategy, 0) + 1

    save_daily(data)

def get_compression_stats() -> dict[str, Any]:
    """Get compression stats from today's analytics."""
    data = load_daily()
    return data.get("compression", {
        "total_compressions": 0,
        "total_tokens_saved": 0,
        "avg_reduction_pct": 0.0,
    })

# Modified: 2026-02-11T12:00:00Z | Author: COPILOT | Change: Add honesty audit integration to analytics — evidence-backed codebase metrics

def get_honesty_audit() -> dict[str, Any]:
    """Get evidence-backed codebase honesty audit metrics.

    Returns corrected productivity multiplier, code composition breakdown,
    instruction duplication measurements, and test health — all with
    measured evidence rather than inflated COCOMO fantasies.

    This function is the authoritative source for codebase size and
    productivity claims. Any public-facing metric should reference
    this data, not ad-hoc estimates.
    """
    try:
        from slate.codebase_honesty_audit import run_full_audit
        audit = run_full_audit()
        return {
            "status": "ok",
            "audit": audit,
        }
    except Exception as e:
        logger.exception("Error: %s", e)

        return {
            "status": "error",
            "error": "Internal server error",
            "audit": None,
        }

def print_honesty_audit() -> None:
    """Pretty-print the codebase honesty audit."""
    result = get_honesty_audit()
    if result["status"] != "ok" or not result["audit"]:
        print(f"\n  ✗ Honesty audit failed: {result.get('error', 'unknown')}")
        return

    # Modified: 2026-02-11T14:00:00Z | Author: COPILOT | Change: Fix key mappings to match run_full_audit() return structure
    audit = result["audit"]
    comp = audit.get("composition", {})
    mult = audit.get("corrected_multiplier", {})
    dedup = audit.get("instruction_duplication", {})
    tests = audit.get("test_quality", {})

    # Extract nested values from corrected_multiplier structure
    raw = mult.get("raw_totals", {})
    eff = mult.get("effective_lines", {})
    prod = mult.get("productivity", {})
    mult.get("honesty_discounts", {})

    gross = raw.get("gross_lines", comp.get("total_lines", 0))
    effective = eff.get("total", 0)
    ratio = effective / gross if gross > 0 else 0

    print()
    print("  ╔═══════════════════════════════════════════════════════════╗")
    print("  ║   CODEBASE HONESTY AUDIT — Evidence-Backed Metrics       ║")
    print("  ╚═══════════════════════════════════════════════════════════╝")
    print()

    print("  ── Code Composition ────────────────────────────────────────")
    print(f"  Gross Lines:       {gross:>12,}")
    print(f"  Effective Lines:   {effective:>12,}")
    print(f"  Honesty Ratio:     {ratio:>11.1%}")
    for key, cat in comp.get("categories", {}).items():
        if isinstance(cat, dict):
            print(f"    {cat.get('type', key):<30s} {cat.get('lines', 0):>10,} lines  [{cat.get('files', 0)} files]")
    print()

    print("  ── Instruction Duplication ─────────────────────────────────")
    print(f"  Files Measured:    {dedup.get('instruction_files', 0)}")
    print(f"  Total Lines:       {dedup.get('total_instruction_lines', 0):>12,}")
    print(f"  Avg Duplication:   {dedup.get('duplication_ratio', 0):.1f}x")
    print()

    print("  ── Test Health ────────────────────────────────────────────")
    pass_rate = tests.get('pass_rate_pct', 0) / 100
    print(f"  Pass Rate:         {pass_rate:>10.1%}")
    print(f"  Tests Passed:      {tests.get('passed', 0):>12,}")
    print(f"  Tests Failed:      {tests.get('failed', 0):>12,}")
    print()

    multiplier = prod.get("corrected_multiplier", 0)
    dev_days = prod.get("trad_dev_days_equivalent", 0)
    person_years = round(dev_days / 260, 1) if dev_days else 0
    market_value = int(dev_days * 750)  # ~$750/dev-day blended rate
    active = prod.get("active_days", 0)

    print("  ── Corrected Multiplier ──────────────────────────────────")
    print(f"  Multiplier:        {multiplier:>12.0f}x")
    print(f"  Equiv Dev-Days:    {dev_days:>12,.0f}")
    print(f"  Equiv Person-Years:{person_years:>12.1f}")
    print(f"  Equiv Market Value:${market_value:>11,}")
    print(f"  Active Dev Days:   {active:>12}")
    print(f"  Method:            Evidence-backed (not COCOMO)")
    print()
    print(f"  {mult.get('verdict', '')}")
    print()

# Modified: 2026-02-11T06:40:00Z | Author: COPILOT | Change: Add --traffic and --leaderboard CLI commands for per-model throughput analysis from token ledger

def get_traffic_stats() -> dict[str, Any]:
    """Read the token ledger (JSONL) and compute per-model traffic stats.

    Returns per-model breakdown with:
      - Request count, total tokens, prompt tokens, completion tokens
      - Average tok/s, min/max tok/s, total duration
      - GPU assignment, last-seen timestamp
    """
    ledger_file = ANALYTICS_DIR / "token_ledger.jsonl"
    if not ledger_file.exists():
        return {"models": {}, "totals": {"requests": 0, "total_tokens": 0, "total_duration_s": 0}}

    models: dict[str, dict[str, Any]] = {}
    total_requests = 0
    total_tokens = 0
    total_duration_ms = 0

    for line in ledger_file.read_text(encoding="utf-8").strip().split("\n"):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        model = entry.get("model", "unknown")
        prompt_tok = entry.get("prompt_tok", 0)
        completion_tok = entry.get("completion_tok", 0)
        dur_ms = entry.get("dur_ms", 0)
        gpu = entry.get("gpu", 0)
        ts = entry.get("ts", "")

        tok_total = prompt_tok + completion_tok
        tok_s = (completion_tok / dur_ms * 1000.0) if dur_ms > 0 else 0.0

        if model not in models:
            models[model] = {
                "requests": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "total_duration_ms": 0,
                "gpu_id": gpu,
                "tok_s_values": [],
                "first_seen": ts,
                "last_seen": ts,
            }

        m = models[model]
        m["requests"] += 1
        m["prompt_tokens"] += prompt_tok
        m["completion_tokens"] += completion_tok
        m["total_tokens"] += tok_total
        m["total_duration_ms"] += dur_ms
        m["tok_s_values"].append(tok_s)
        m["last_seen"] = ts
        if ts and (not m["first_seen"] or ts < m["first_seen"]):
            m["first_seen"] = ts

        total_requests += 1
        total_tokens += tok_total
        total_duration_ms += dur_ms

    # Compute aggregates per model
    for m in models.values():
        vals = m.pop("tok_s_values")
        m["avg_tok_s"] = round(sum(vals) / len(vals), 1) if vals else 0.0
        m["min_tok_s"] = round(min(vals), 1) if vals else 0.0
        m["max_tok_s"] = round(max(vals), 1) if vals else 0.0
        m["total_duration_s"] = round(m["total_duration_ms"] / 1000, 2)

    return {
        "models": models,
        "totals": {
            "requests": total_requests,
            "total_tokens": total_tokens,
            "total_duration_s": round(total_duration_ms / 1000, 2),
        },
    }

def print_traffic_stats() -> None:
    """Pretty-print traffic stats from the token ledger."""
    stats = get_traffic_stats()
    models = stats["models"]
    totals = stats["totals"]

    print()
    print("  ╔═══════════════════════════════════════════════════════════════════════╗")
    print("  ║        S.L.A.T.E. TRAFFIC ANALYSIS (Token Ledger)                    ║")
    print("  ╚═══════════════════════════════════════════════════════════════════════╝")
    print()

    if not models:
        print("  No traffic data recorded yet.")
        return

    # Sort by request count descending
    sorted_models = sorted(models.items(), key=lambda x: x[1]["requests"], reverse=True)

    print(f"  {'Model':<22s} {'Reqs':>5s} {'Tokens':>8s} {'Prompt':>8s} {'Compl':>8s} {'Avg tok/s':>10s} {'GPU':>4s} {'Duration':>10s}")
    print(f"  {'─' * 22} {'─' * 5} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 10} {'─' * 4} {'─' * 10}")

    for name, m in sorted_models:
        print(
            f"  {name:<22s} {m['requests']:>5d} {m['total_tokens']:>8,} "
            f"{m['prompt_tokens']:>8,} {m['completion_tokens']:>8,} "
            f"{m['avg_tok_s']:>10.1f} {m['gpu_id']:>4d} {m['total_duration_s']:>9.1f}s"
        )

    print()
    print(f"  Total:  {totals['requests']} requests  |  {totals['total_tokens']:,} tokens  |  {totals['total_duration_s']:.1f}s compute time")
    print()

def print_leaderboard() -> None:
    """Pretty-print model speed leaderboard from the token ledger."""
    stats = get_traffic_stats()
    models = stats["models"]

    print()
    print("  ╔═══════════════════════════════════════════════════════════════════════╗")
    print("  ║        S.L.A.T.E. MODEL SPEED LEADERBOARD                            ║")
    print("  ╚═══════════════════════════════════════════════════════════════════════╝")
    print()

    if not models:
        print("  No traffic data recorded yet.")
        return

    # Sort by avg tok/s descending
    sorted_models = sorted(models.items(), key=lambda x: x[1]["avg_tok_s"], reverse=True)

    rank = 1
    for name, m in sorted_models:
        bar_len = int(m["avg_tok_s"] / 5)  # 5 tok/s per block
        bar = "█" * min(bar_len, 40)
        medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"  {rank}."
        print(f"  {medal} {name:<22s} {m['avg_tok_s']:>7.1f} tok/s  {bar}")
        print(f"       {m['requests']:>5} calls  |  min {m['min_tok_s']:.0f}  |  max {m['max_tok_s']:.0f}  |  GPU {m['gpu_id']}")
        rank += 1

    print()

# ── CLI ──────────────────────────────────────────────────────────────────────

def print_summary() -> None:
    """Pretty-print analytics summary."""
    s = get_summary()
    t = s.get("totals", {})

    print()
    print("  ╔═══════════════════════════════════════════════════════════╗")
    print("  ║        S.L.A.T.E. ANALYTICS SUMMARY                     ║")
    print(f"  ║        Version: {VERSION:<20s}                    ║")
    print("  ╚═══════════════════════════════════════════════════════════╝")
    print()

    period = s.get("period", {})
    print(f"  Period: {period.get('start', 'N/A')} → {period.get('end', 'N/A')} ({period.get('days', 0)} days)")
    print()

    print("  ── Token Usage ──────────────────────────────────────────")
    print(f"  Total Tokens:    {t.get('total_tokens', 0):>12,}")
    print(f"    Input:         {t.get('total_input_tokens', 0):>12,}")
    print(f"    Output:        {t.get('total_output_tokens', 0):>12,}")
    print(f"  Local Tokens:    {t.get('local_tokens', 0):>12,} ({t.get('local_percentage', 100):.1f}%)")
    print(f"  Cloud Tokens:    {t.get('cloud_tokens', 0):>12,}")
    print()

    print("  ── Cost Breakdown ───────────────────────────────────────")
    print(f"  Total Cost:      ${t.get('total_cost_usd', 0):>10.4f}")
    for prov, pdata in s.get("by_provider", {}).items():
        print(f"    {prov:<16s} ${pdata.get('total_cost_usd', 0):>10.4f}  ({pdata.get('total_tokens', 0):,} tokens)")
    print()

    print(f"  Total Requests:  {t.get('total_requests', 0):>12,}")
    print()

def print_system_specs() -> None:
    """Pretty-print development system specs."""
    hw = DEVELOPMENT_SYSTEM["hardware"]
    sw = DEVELOPMENT_SYSTEM["software"]
    ai = DEVELOPMENT_SYSTEM["recommended_ai"]

    print()
    print("  ╔═══════════════════════════════════════════════════════════╗")
    print("  ║   SLATE Development Reference System                     ║")
    print("  ╚═══════════════════════════════════════════════════════════╝")
    print()

    cpu = hw["cpu"]
    print(f"  CPU:          {cpu['model']}")
    print(f"                {cpu['cores']} cores / {cpu['threads']} threads @ {cpu['base_clock_mhz']} MHz")
    print()

    for gpu in hw["gpu"]:
        print(f"  GPU {gpu['index']}:        {gpu['model']}")
        print(f"                {gpu['vram_gb']} GB {gpu['vram_type']} — {gpu['pcie']} — Driver {gpu['driver']}")
    print(f"  Total VRAM:   {hw['total_vram_gb']} GB")
    print()

    ram = hw["ram"]
    print(f"  RAM:          {ram['total_gb']} GB {ram['type']} @ {ram['speed_mts']} MT/s")
    print(f"                {ram['sticks']}× {ram['stick_size_gb']} GB {ram['manufacturer']} {ram['part_number']}")
    print()

    mb = hw["motherboard"]
    print(f"  Motherboard:  {mb['manufacturer']} {mb['model']}")
    print()

    for drv in hw["storage"]:
        print(f"  Storage:      {drv['model']} ({drv['capacity_gb']} GB {drv['type']}) — {drv['role']}")
    print()

    print(f"  OS:           {sw['os']}")
    print(f"  Python:       {sw['python']}  |  CUDA: {sw['cuda']}  |  Docker: {sw['docker']}")
    print()

    print("  ── Recommended AI Stack ─────────────────────────────────")
    pa = ai["primary_agent"]
    print(f"  Primary:      {pa['model']} ({pa['provider']})")
    print(f"                {pa['rationale']}")
    li = ai["local_inference"]
    print(f"  Local:        {li['provider']} — {', '.join(li['models'])}")
    cc = ai["code_completion"]
    print(f"  Completions:  {cc['provider']}")
    print()

def main():
    parser = argparse.ArgumentParser(description="SLATE Analytics & Cost Transparency (Spec 026)")
    parser.add_argument("--summary", action="store_true", help="Analytics summary")
    parser.add_argument("--costs", action="store_true", help="Cost breakdown")
    parser.add_argument("--traffic", action="store_true", help="Per-model traffic stats from token ledger")
    parser.add_argument("--leaderboard", action="store_true", help="Model speed leaderboard")
    parser.add_argument("--system-specs", action="store_true", help="Development system specs")
    # Modified: 2026-02-11T12:00:00Z | Author: COPILOT | Change: Add --honesty CLI flag for evidence-backed codebase audit
    parser.add_argument("--honesty", action="store_true", help="Evidence-backed codebase honesty audit")
    parser.add_argument("--record-tokens", nargs=3, metavar=("PROVIDER", "INPUT", "OUTPUT"),
                        help="Record token usage: provider input_tokens output_tokens")
    parser.add_argument("--model", default="unknown", help="Model name for token recording")
    parser.add_argument("--cost", type=float, default=None, help="Explicit cost in USD")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if args.record_tokens:
        provider, inp, out = args.record_tokens
        data = record_tokens(provider, int(inp), int(out), model=args.model, cost_usd=args.cost)
        if args.json:
            print(json.dumps(data.get("totals", {}), indent=2))
        else:
            t = data.get("totals", {})
            print(f"\n  ✓ Recorded: {inp} in / {out} out tokens ({provider})")
            print(f"  Today total: {t.get('total_tokens', 0):,} tokens, ${t.get('total_cost_usd', 0):.4f}")
        return

    if args.system_specs:
        if args.json:
            print(json.dumps(get_system_specs(), indent=2))
        else:
            print_system_specs()
        return

    if args.honesty:
        if args.json:
            print(json.dumps(get_honesty_audit(), indent=2, default=str))
        else:
            print_honesty_audit()
        return

    if args.costs:
        s = get_summary()
        if args.json:
            print(json.dumps({
                "totals": s.get("totals", {}),
                "by_provider": s.get("by_provider", {}),
                "daily_costs": s.get("daily_costs", []),
                "cost_rates": COST_RATES,
            }, indent=2))
        else:
            print_summary()
        return

    if args.traffic:
        if args.json:
            print(json.dumps(get_traffic_stats(), indent=2))
        else:
            print_traffic_stats()
        return

    if args.leaderboard:
        if args.json:
            stats = get_traffic_stats()
            leaderboard = sorted(
                stats["models"].items(),
                key=lambda x: x[1]["avg_tok_s"],
                reverse=True,
            )
            print(json.dumps([{"model": n, **m} for n, m in leaderboard], indent=2))
        else:
            print_leaderboard()
        return

    # Default: summary
    if args.json:
        print(json.dumps(get_analytics_data(), indent=2))
    else:
        print_summary()

if __name__ == "__main__":
    main()
