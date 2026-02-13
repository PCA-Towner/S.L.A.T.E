"""Check if bare imports are used in code (not just strings/decorators)."""
import re

files = {
    "tests/test_discord_agents.py": [("discord_agents", 287), ("discord_ai_router", 294)],
    "tests/test_slate_orchestrator.py": [("slate_orchestrator", 106)],
    "tests/test_slate_service_watchdog.py": [("slate_service_watchdog", 105)],
    "tests/test_claude_agent_sdk_integration.py": [("claude_agent_sdk_integration", 22)],
    "tests/test_claude_code_validator.py": [("claude_code_validator", 23)],
    "tests/test_install_copilot_sdk.py": [("install_copilot_sdk", 21)],
    "tests/test_k8s_entrypoints.py": [("k8s_entrypoints", 23)],
    "tests/test_slate_copilot_sdk.py": [("slate_copilot_sdk", 21)],
    "tests/test_slate_k8s_deploy.py": [("slate_k8s_deploy", 22)],
}

for f, mods in files.items():
    try:
        lines = open(f, encoding="utf-8").readlines()
    except FileNotFoundError:
        print(f"SKIP {f}")
        continue
    for basename, import_line in mods:
        code_uses = 0
        for i, line in enumerate(lines):
            if i == import_line - 1:
                continue
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if stripped.startswith("import") or stripped.startswith("from"):
                continue
            # Check for basename.something NOT inside a string
            pat = rf"\b{re.escape(basename)}\.\w+"
            if re.search(pat, line):
                # Check if it's inside a @patch or string
                if stripped.startswith("@patch"):
                    continue
                # Simple heuristic: if the reference is part of literal string, skip
                in_string = False
                for match in re.finditer(pat, line):
                    pos = match.start()
                    # Count quotes before pos
                    before = line[:pos]
                    q1 = before.count('"') % 2
                    q2 = before.count("'") % 2
                    if q1 == 0 and q2 == 0:
                        code_uses += 1
                    else:
                        in_string = True

        if code_uses > 0:
            print(f"{f}: {basename} — {code_uses} code uses (KEEP bare import)")
        else:
            print(f"{f}: {basename} — 0 code uses (SAFE to remove bare import)")
