"""
Fix stack-trace-exposure in dashboard server and other security alerts.
# Modified: 2026-02-12T19:00:00Z | Author: COPILOT | Change: Targeted fix for str(e) exposure patterns
"""
import re
import os
from pathlib import Path

WORKSPACE = Path(os.environ.get('SLATE_WORKSPACE', r'E:\11132025'))
fixed_count = 0


def fix_stack_trace_file(filepath):
    """Fix all str(e) exposure patterns in a file."""
    global fixed_count
    full_path = WORKSPACE / filepath
    if not full_path.exists():
        return 0

    with open(full_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    count = 0

    # Pattern 1: JSONResponse with str(e) in content
    # return JSONResponse(content={"error": str(e)}, status_code=500)
    # -> return JSONResponse(content={"error": "Internal server error"}, status_code=500)
    pattern1 = re.compile(
        r'(return\s+JSONResponse\s*\([^)]*"error":\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern1.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 2: JSONResponse with "message": str(e)
    pattern2 = re.compile(
        r'("message":\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern2.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 3: JSONResponse with "detail": str(e)
    pattern3 = re.compile(
        r'("detail":\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern3.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 4: "error": f"..." with {e} or {str(e)}
    pattern4 = re.compile(
        r'"error":\s*f"[^"]*\{(?:str\()?(e|ex|err|exc)(?:\))?\}[^"]*"'
    )
    content, n = pattern4.subn(r'"error": "Internal server error"', content)
    count += n

    # Pattern 5: "error": f'...' with {e} or {str(e)}
    pattern5 = re.compile(
        r""""error":\s*f'[^']*\{(?:str\()?(e|ex|err|exc)(?:\))?\}[^']*'"""
    )
    content, n = pattern5.subn(r'"error": "Internal server error"', content)
    count += n

    # Pattern 6: Bare str(e) assigned to error dict key
    # "error": str(e)  or  entry["error"] = str(e)
    pattern6 = re.compile(
        r'(\[?"error"\]?\s*[:=]\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern6.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 7: traceback.format_exc() in response
    pattern7 = re.compile(
        r'(["\'"]error["\'"]:\s*)traceback\.format_exc\(\)'
    )
    content, n = pattern7.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 8: "output": str(e) in step dicts
    pattern8 = re.compile(
        r'("(?:output|reason|details)":\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern8.subn(r'\1"Error occurred"', content)
    count += n

    # Pattern 9: websocket.send_json({"type": "error", "message": str(e)})
    pattern9 = re.compile(
        r'(send_json\s*\(\s*\{[^}]*"message":\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern9.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 10: HTTPException(detail=str(e))
    pattern10 = re.compile(
        r'(HTTPException\s*\([^)]*detail\s*=\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern10.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 11: raise HTTPException(status_code=xxx, detail=f"...{e}...")
    pattern11 = re.compile(
        r'(detail\s*=\s*)f"[^"]*\{(?:str\()?(e|ex|err|exc)(?:\))?\}[^"]*"'
    )
    content, n = pattern11.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 12: Generic f-string with {e} in return statements
    # return {"error": f"Failed: {e}"}
    pattern12 = re.compile(
        r'("error":\s*)f"[^"]*\{(e|ex|err|exc)\}[^"]*"'
    )
    content, n = pattern12.subn(r'\1"Internal server error"', content)
    count += n

    # Pattern 13: VARIABLE = str(e) where used in response
    # SCHEMATIC_API_ERROR = str(e)
    pattern13 = re.compile(
        r'(\w+_ERROR\s*=\s*)str\((e|ex|err|exc)\)'
    )
    content, n = pattern13.subn(r'\1"Internal server error"', content)
    count += n

    # Now ensure each except block that HAD str(e) has proper logging
    # Find except blocks that return errors but don't log
    lines = content.split('\n')
    new_lines = []
    i = 0
    added_logs = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # If this is an except line
        if stripped.startswith('except') and ':' in stripped:
            indent = len(line) - len(line.lstrip())
            body_indent = indent + 4

            # Check if next few lines have logging
            has_logging = False
            has_return_error = False
            check_end = min(i + 6, len(lines))
            for j in range(i + 1, check_end):
                if j < len(lines):
                    jline = lines[j].strip()
                    if jline.startswith(('logger.', 'logging.')):
                        has_logging = True
                    if 'Internal server error' in jline:
                        has_return_error = True
                    # Stop if we hit another block
                    if jline.startswith(('except', 'finally:', 'else:', 'def ', 'class ', '@')):
                        break

            # Add logging if there's an error return but no logging
            if has_return_error and not has_logging:
                # Extract exception variable name
                var_match = re.search(r'as\s+(\w+)', stripped)
                if var_match:
                    var_name = var_match.group(1)
                    new_lines.append(line)
                    new_lines.append(' ' * body_indent + f'logger.exception("Error: %s", {var_name})\n')
                    added_logs += 1
                    i += 1
                    continue

        new_lines.append(line)
        i += 1

    if added_logs > 0:
        content = '\n'.join(new_lines)
        count += added_logs

    if content != original:
        with open(full_path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        fixed_count += count
        print(f"  Fixed {count:3d} str(e) exposures in {filepath}")

    return count


# Files known to have stack-trace-exposure
TARGET_FILES = [
    'agents/slate_dashboard_server.py',
    'slate/interactive_api.py',
    'slate/slate_discord_bot.py',
    'slate/guided_mode.py',
    'slate/slate_unified_autonomous.py',
    'slate/slate_installer.py',
    'slate/slate_orchestrator.py',
    'slate/slate_live_update.py',
    'slate/dev_cycle_engine.py',
    'slate/claude_code_manager.py',
    'slate/adaptive_instructions.py',
    'slate/forge_ai_engine.py',
    'slate/slate_ai_scheduler.py',
    'slate/slate_ai_orchestrator.py',
    'slate/module_registry.py',
    'slate/slate_dependency_scanner.py',
    'slate/slate_community.py',
    'slate/project_onboarding.py',
    'slate/slate_generative_ui.py',
    'slate/discord_showcase.py',
    'slate/dependency_resolver.py',
    'slate/discord_interactive.py',
    'slate/discord_onboarding.py',
    'slate/discord_workflows.py',
    'slate/slate_gpu_perf_analysis.py',
    'slate/schematic_sdk/svg_renderer.py',
    'slate/slate_k8s_deploy.py',
    'slate/slate_multi_runner.py',
    'slate/slate_real_multi_runner.py',
    'slate/slate_setup_validator.py',
    'slate/slate_control_panel.py',
    'slate/discord_ai_router.py',
    'slate/discord_bot_security.py',
    'slate/discord_live_dashboard.py',
    'slate/slate_watcher.py',
    'slate/slate_warmup.py',
    'slate/slate_updater.py',
    'slate/slate_token_system.py',
    'slate/slate_personalization.py',
    'slate/monitoring.py',
    'slate/notification_system.py',
    'install_slate.py',
    'install_slate_fixed.py',
    'docker/slate-project/slate_project_runtime.py',
]

# Also scan all Python files in slate/ for str(e) patterns
import glob
all_py = glob.glob(str(WORKSPACE / 'slate' / '**' / '*.py'), recursive=True)
all_py += glob.glob(str(WORKSPACE / 'agents' / '*.py'))
all_py += glob.glob(str(WORKSPACE / 'tests' / '*.py'))
all_py += glob.glob(str(WORKSPACE / 'slate_web' / '**' / '*.py'), recursive=True)
all_py += glob.glob(str(WORKSPACE / 'slate_core' / '**' / '*.py'), recursive=True)

# Get relative paths
all_files = set()
for p in all_py:
    rel = os.path.relpath(p, WORKSPACE).replace('\\', '/')
    all_files.add(rel)

# Add explicit targets
for f in TARGET_FILES:
    all_files.add(f)

# print(f"Scanning {len(all_files)} Python files for str(e) exposure patterns...")
total = 0
for filepath in sorted(all_files):
    n = fix_stack_trace_file(filepath)
    total += n

# print(f"\nTotal str(e) exposure fixes: {total}")
