#!/usr/bin/env bash
# Modified: 2026-02-10T19:15:00Z | Author: COPILOT | Change: Create Grok-compatible SLATE test suite (bash)
# SLATE Test Suite — Cross-platform bash version
# Run: bash test_slate.sh  OR  ./test_slate.sh
# Expects: Python 3.11+ in .venv, workspace root as CWD

set -euo pipefail

PYTHON="${PYTHON:-./venv/bin/python}"
# Windows WSL / Git Bash fallback
if [ -f ".venv/Scripts/python.exe" ]; then
    PYTHON=".venv/Scripts/python.exe"
elif [ -f ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
fi

PASS=0
FAIL=0
SKIP=0
TOTAL=0
RESULTS=""

# ── Helpers ──────────────────────────────────────────────────────────────────
run_test() {
    local name="$1"
    shift
    TOTAL=$((TOTAL + 1))
    local output
    if output=$("$@" 2>&1); then
        PASS=$((PASS + 1))
        RESULTS="${RESULTS}\n  ✓ ${name}"
        return 0
    else
        FAIL=$((FAIL + 1))
        RESULTS="${RESULTS}\n  ✗ ${name}: $(echo "$output" | tail -1)"
        return 1
    fi
}

skip_test() {
    local name="$1"
    local reason="$2"
    TOTAL=$((TOTAL + 1))
    SKIP=$((SKIP + 1))
    RESULTS="${RESULTS}\n  ○ ${name} (SKIPPED: ${reason})"
}

# ── Banner ───────────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  S.L.A.T.E. Test Suite"
echo "  $(date -Iseconds 2>/dev/null || date)"
echo "════════════════════════════════════════════════════════════════"
echo ""

# ── 1. Syntax & Compilation ─────────────────────────────────────────────────
echo "[1/8] Syntax & Compilation"
run_test "install_slate.py compiles" $PYTHON -c "import py_compile; py_compile.compile('install_slate.py', doraise=True)" || true
run_test "install_slate.py AST parse" $PYTHON -c "import ast; ast.parse(open('install_slate.py',encoding='utf-8').read())" || true

# Core SDK modules
for mod in slate/slate_status.py slate/slate_runtime.py slate/slate_workflow_manager.py \
           slate/slate_orchestrator.py slate/slate_benchmark.py slate/slate_hardware_optimizer.py \
           slate/mcp_server.py slate/mcp_http_bridge.py slate/slate_k8s_deploy.py \
           slate/action_guard.py slate/pii_scanner.py; do
    if [ -f "$mod" ]; then
        run_test "$mod compiles" $PYTHON -c "import py_compile; py_compile.compile('$mod', doraise=True)" || true
    else
        skip_test "$mod compiles" "file not found"
    fi
done

# ── 2. Installer Self-Check ─────────────────────────────────────────────────
echo "[2/8] Installer Self-Check"
run_test "install_slate.py --check" $PYTHON install_slate.py --check || true

# ── 3. Runtime Integration ──────────────────────────────────────────────────
echo "[3/8] Runtime Integration"
run_test "slate_status --quick" $PYTHON slate/slate_status.py --quick || true
run_test "slate_runtime --check-all" $PYTHON slate/slate_runtime.py --check-all || true

# ── 4. Workflow Manager ─────────────────────────────────────────────────────
echo "[4/8] Workflow Manager"
run_test "workflow --status" $PYTHON slate/slate_workflow_manager.py --status || true

# ── 5. MCP Server ───────────────────────────────────────────────────────────
echo "[5/8] MCP Tools"
if [ -f "slate/mcp_http_bridge.py" ]; then
    run_test "mcp_http_bridge --list" $PYTHON slate/mcp_http_bridge.py --list || true
else
    skip_test "mcp_http_bridge --list" "file not found"
fi

# ── 6. Dashboard Endpoints ──────────────────────────────────────────────────
echo "[6/8] Dashboard Endpoints"
check_endpoint() {
    local name="$1"
    local url="$2"
    TOTAL=$((TOTAL + 1))
    if $PYTHON -c "
import urllib.request, sys
try:
    r = urllib.request.urlopen('$url', timeout=5)
    sys.exit(0 if r.status == 200 else 1)
except Exception:
    sys.exit(1)
" 2>/dev/null; then
        PASS=$((PASS + 1))
        RESULTS="${RESULTS}\n  ✓ ${name}"
    else
        FAIL=$((FAIL + 1))
        RESULTS="${RESULTS}\n  ✗ ${name}: endpoint unreachable"
    fi
}

check_endpoint "/health" "http://127.0.0.1:8080/health"
check_endpoint "/api/status" "http://127.0.0.1:8080/api/status"
check_endpoint "/api/system/gpu" "http://127.0.0.1:8080/api/system/gpu"

# ── 7. File Existence ───────────────────────────────────────────────────────
echo "[7/8] File Existence"
for f in grok-slate.html install_slate.py slate/mcp_http_bridge.py slate/mcp_server.py \
         agents/slate_dashboard_server.py pyproject.toml requirements.txt \
         Dockerfile README.md AGENTS.md design-tokens.json; do
    if [ -f "$f" ]; then
        run_test "$f exists" true || true
    else
        run_test "$f exists" false || true
    fi
done

# ── 8. Unit Tests (pytest) ──────────────────────────────────────────────────
echo "[8/8] Unit Tests"
if $PYTHON -m pytest --version >/dev/null 2>&1; then
    run_test "pytest tests/" $PYTHON -m pytest tests/ -x -q --tb=no 2>&1 || true
else
    skip_test "pytest tests/" "pytest not installed"
fi

# ── Summary ──────────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Results"
echo "════════════════════════════════════════════════════════════════"
echo -e "$RESULTS"
echo ""
RATE=0
if [ $TOTAL -gt 0 ]; then
    RATE=$(( (PASS * 100) / TOTAL ))
fi
echo "  Total: $TOTAL  |  Pass: $PASS  |  Fail: $FAIL  |  Skip: $SKIP"
echo "  Pass Rate: ${RATE}%"
echo ""
if [ $FAIL -eq 0 ]; then
    echo "  ✓ ALL TESTS PASSED"
else
    echo "  ✗ ${FAIL} test(s) failed"
fi
echo "════════════════════════════════════════════════════════════════"
exit $FAIL
