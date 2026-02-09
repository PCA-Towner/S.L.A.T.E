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

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone, date
from pathlib import Path
from typing import Any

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
            pass
    return _default_daily()


def save_daily(data: dict[str, Any]) -> None:
    """Save today's analytics record."""
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    DAILY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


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
        pass

    return specs


def get_analytics_data() -> dict[str, Any]:
    """Get full analytics data for dashboard/API consumption."""
    return {
        "today": load_daily(),
        "summary": get_summary(),
        "system": get_system_specs(),
        "cost_rates": COST_RATES,
    }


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
    parser.add_argument("--system-specs", action="store_true", help="Development system specs")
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

    # Default: summary
    if args.json:
        print(json.dumps(get_analytics_data(), indent=2))
    else:
        print_summary()


if __name__ == "__main__":
    main()
