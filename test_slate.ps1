# Modified: 2026-02-10T19:15:00Z | Author: COPILOT | Change: Create Grok-compatible SLATE test suite (PowerShell native)
# SLATE Test Suite — PowerShell native version
# Run: .\test_slate.ps1  (pwsh or powershell)
# Expects: Python 3.11+ in .venv, workspace root as CWD

param(
    [switch]$Verbose,
    [switch]$Json
)

$ErrorActionPreference = "Continue"
$Python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }

$Pass = 0; $Fail = 0; $Skip = 0; $Total = 0
$Results = @()

# ── Helpers ──────────────────────────────────────────────────────────────────
function Run-Test {
    param([string]$Name, [scriptblock]$Test)
    $script:Total++
    try {
        $output = & $Test 2>&1
        if ($LASTEXITCODE -eq 0 -or $LASTEXITCODE -eq $null) {
            $script:Pass++
            $script:Results += [PSCustomObject]@{ Status = "PASS"; Name = $Name; Detail = "" }
            if ($Verbose) { Write-Host "  [PASS] $Name" -ForegroundColor Green }
        } else {
            $script:Fail++
            $detail = ($output | Select-Object -Last 1) -as [string]
            $script:Results += [PSCustomObject]@{ Status = "FAIL"; Name = $Name; Detail = $detail }
            if ($Verbose) { Write-Host "  [FAIL] $Name - $detail" -ForegroundColor Red }
        }
    } catch {
        $script:Fail++
        $script:Results += [PSCustomObject]@{ Status = "FAIL"; Name = $Name; Detail = $_.Exception.Message }
        if ($Verbose) { Write-Host "  [FAIL] $Name - $($_.Exception.Message)" -ForegroundColor Red }
    }
}

function Skip-Test {
    param([string]$Name, [string]$Reason)
    $script:Total++
    $script:Skip++
    $script:Results += [PSCustomObject]@{ Status = "SKIP"; Name = $Name; Detail = $Reason }
    if ($Verbose) { Write-Host "  [SKIP] $Name ($Reason)" -ForegroundColor Yellow }
}

function Test-Endpoint {
    param([string]$Name, [string]$Url)
    $script:Total++
    try {
        & $Python -c "import urllib.request,sys; r=urllib.request.urlopen('$Url',timeout=5); sys.exit(0 if r.status==200 else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) {
            $script:Pass++
            $script:Results += [PSCustomObject]@{ Status = "PASS"; Name = $Name; Detail = "" }
        } else { throw "non-200" }
    } catch {
        $script:Fail++
        $script:Results += [PSCustomObject]@{ Status = "FAIL"; Name = $Name; Detail = "endpoint unreachable" }
    }
}

# ── Banner ───────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host ("=" * 64)
Write-Host "  S.L.A.T.E. Test Suite"
Write-Host "  $(Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK')"
Write-Host ("=" * 64)
Write-Host ""

# ── 1. Syntax & Compilation ─────────────────────────────────────────────────
Write-Host "[1/8] Syntax & Compilation"
Run-Test "install_slate.py compiles" { & $Python -c "import py_compile; py_compile.compile('install_slate.py', doraise=True)" }
Run-Test "install_slate.py AST parse" { & $Python -c "import ast; ast.parse(open('install_slate.py',encoding='utf-8').read())" }

$coreMods = @(
    "slate/slate_status.py", "slate/slate_runtime.py", "slate/slate_workflow_manager.py",
    "slate/slate_orchestrator.py", "slate/slate_benchmark.py", "slate/slate_hardware_optimizer.py",
    "slate/mcp_server.py", "slate/mcp_http_bridge.py", "slate/slate_k8s_deploy.py",
    "slate/action_guard.py", "slate/pii_scanner.py"
)
foreach ($mod in $coreMods) {
    if (Test-Path $mod) {
        Run-Test "$mod compiles" { & $Python -c "import py_compile; py_compile.compile('$mod', doraise=True)" }
    } else {
        Skip-Test "$mod compiles" "file not found"
    }
}

# ── 2. Installer Self-Check ─────────────────────────────────────────────────
Write-Host "[2/8] Installer Self-Check"
Run-Test "install_slate.py --check" { & $Python install_slate.py --check }

# ── 3. Runtime Integration ──────────────────────────────────────────────────
Write-Host "[3/8] Runtime Integration"
Run-Test "slate_status --quick" { & $Python slate/slate_status.py --quick }
Run-Test "slate_runtime --check-all" { & $Python slate/slate_runtime.py --check-all }

# ── 4. Workflow Manager ─────────────────────────────────────────────────────
Write-Host "[4/8] Workflow Manager"
Run-Test "workflow --status" { & $Python slate/slate_workflow_manager.py --status }

# ── 5. MCP Tools ────────────────────────────────────────────────────────────
Write-Host "[5/8] MCP Tools"
if (Test-Path "slate/mcp_http_bridge.py") {
    Run-Test "mcp_http_bridge --list" { & $Python slate/mcp_http_bridge.py --list }
} else {
    Skip-Test "mcp_http_bridge --list" "file not found"
}

# ── 6. Dashboard Endpoints ──────────────────────────────────────────────────
Write-Host "[6/8] Dashboard Endpoints"
Test-Endpoint "/health" "http://127.0.0.1:8080/health"
Test-Endpoint "/api/status" "http://127.0.0.1:8080/api/status"
Test-Endpoint "/api/system/gpu" "http://127.0.0.1:8080/api/system/gpu"

# ── 7. File Existence ───────────────────────────────────────────────────────
Write-Host "[7/8] File Existence"
$requiredFiles = @(
    "grok-slate.html", "install_slate.py", "slate/mcp_http_bridge.py",
    "slate/mcp_server.py", "agents/slate_dashboard_server.py",
    "pyproject.toml", "requirements.txt", "Dockerfile",
    "README.md", "AGENTS.md", "design-tokens.json"
)
foreach ($f in $requiredFiles) {
    if (Test-Path $f) {
        Run-Test "$f exists" { $true }
    } else {
        Run-Test "$f exists" { throw "not found"; exit 1 }
    }
}

# ── 8. Unit Tests (pytest) ──────────────────────────────────────────────────
Write-Host "[8/8] Unit Tests"
$pytestAvail = & $Python -m pytest --version 2>$null
if ($LASTEXITCODE -eq 0) {
    Run-Test "pytest tests/" { & $Python -m pytest tests/ -x -q --tb=no }
} else {
    Skip-Test "pytest tests/" "pytest not installed"
}

# ── Summary ──────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host ("=" * 64)
Write-Host "  Results"
Write-Host ("=" * 64)

foreach ($r in $Results) {
    $icon = switch ($r.Status) { "PASS" { "[OK]" } "FAIL" { "[XX]" } "SKIP" { "[--]" } default { "[??]" } }
    $color = switch ($r.Status) { "PASS" { "Green" } "FAIL" { "Red" } "SKIP" { "Yellow" } default { "White" } }
    $line = "  $icon $($r.Name)"
    if ($r.Detail -and $r.Detail -ne "") { $line += " - $($r.Detail)" }
    Write-Host $line -ForegroundColor $color
}

$Rate = if ($Total -gt 0) { [math]::Round(($Pass / $Total) * 100) } else { 0 }
Write-Host ""
Write-Host "  Total: $Total  |  Pass: $Pass  |  Fail: $Fail  |  Skip: $Skip"
Write-Host "  Pass Rate: ${Rate}%"
Write-Host ""

if ($Fail -eq 0) {
    Write-Host "  [OK] ALL TESTS PASSED" -ForegroundColor Green
} else {
    Write-Host "  [XX] $Fail test(s) failed" -ForegroundColor Red
}
Write-Host ("=" * 64)

if ($Json) {
    $summary = @{
        timestamp = (Get-Date -Format 'o')
        total     = $Total
        pass      = $Pass
        fail      = $Fail
        skip      = $Skip
        rate      = $Rate
        results   = $Results
    }
    $summary | ConvertTo-Json -Depth 3
}

exit $Fail
