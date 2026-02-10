# ============================================================
# SLATE Discord Bot Launcher
# Modified: 2026-02-09T18:24:00-05:00 | Author: Gemini (Antigravity)
# AI Note: When modifying this file, add a dated comment with your agent name.
# ============================================================
# Usage:
#   .\launch_bot.ps1                      # Start with .env file
#   .\launch_bot.ps1 -Token "your_token"  # Start with inline token
#   .\launch_bot.ps1 -Stop                # Stop running bot
#   .\launch_bot.ps1 -Status              # Check bot status
# ============================================================

param(
    [string]$Token,
    [string]$GuildId,
    [string]$OwnerId,
    [switch]$Stop,
    [switch]$Status,
    [switch]$Docker
)

$ErrorActionPreference = "Continue"
$BotScript = "slate/slate_discord_bot.py"
$EnvFile = ".env"

# ── Stop ──────────────────────────────────────────────────────
if ($Stop) {
    Write-Host "`n  ⏹️  Stopping SLATE Discord bot..." -ForegroundColor Yellow
    $procs = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%slate_discord_bot%'" -ErrorAction SilentlyContinue
    if ($procs) {
        foreach ($p in $procs) {
            try {
                Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop
                Write-Host "     Killed PID: $($p.ProcessId)" -ForegroundColor Gray
            }
            catch {
                Write-Host "     PID $($p.ProcessId) already gone" -ForegroundColor DarkGray
            }
        }
        Write-Host "  ✅ Bot stopped`n" -ForegroundColor Green
    }
    else {
        Write-Host "  ℹ️  No bot processes found`n" -ForegroundColor Cyan
    }
    exit 0
}

# ── Status ────────────────────────────────────────────────────
if ($Status) {
    $procs = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%slate_discord_bot%'" -ErrorAction SilentlyContinue
    if ($procs) {
        Write-Host "`n  🟢 SLATE Discord bot is RUNNING`n" -ForegroundColor Green
        foreach ($p in $procs) {
            $uptime = (Get-Date) - $p.CreationDate
            Write-Host "     PID: $($p.ProcessId) | Uptime: $($uptime.Hours)h $($uptime.Minutes)m" -ForegroundColor Gray
        }
    }
    else {
        Write-Host "`n  🔴 SLATE Discord bot is NOT RUNNING`n" -ForegroundColor Red
    }
    # Health check
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8086/health" -TimeoutSec 3 -ErrorAction Stop
        Write-Host "  🏥 Health endpoint: $($response.StatusCode) OK`n" -ForegroundColor Green
    }
    catch {
        Write-Host "  🏥 Health endpoint: unreachable`n" -ForegroundColor DarkGray
    }
    exit 0
}

# ── Load .env ─────────────────────────────────────────────────
if (Test-Path $EnvFile) {
    Write-Host "`n  📂 Loading environment from .env..." -ForegroundColor Cyan
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match '^\s*([A-Z_]+)\s*=\s*(.+)\s*$' -and $_ -notmatch '^\s*#') {
            [System.Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], "Process")
        }
    }
}

# Override with command-line params
if ($Token) { $env:DISCORD_BOT_TOKEN = $Token }
if ($GuildId) { $env:DISCORD_GUILD_ID = $GuildId }
if ($OwnerId) { $env:DISCORD_OWNER_ID = $OwnerId }

# ── Validate ──────────────────────────────────────────────────
$missing = @()
if (-not $env:DISCORD_BOT_TOKEN) { $missing += "DISCORD_BOT_TOKEN" }
if (-not $env:DISCORD_GUILD_ID) { $missing += "DISCORD_GUILD_ID" }
if (-not $env:DISCORD_OWNER_ID) { $missing += "DISCORD_OWNER_ID" }

if ($missing.Count -gt 0) {
    Write-Host "`n  ❌ Missing required environment variables:" -ForegroundColor Red
    foreach ($var in $missing) {
        Write-Host "     • $var" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host "  To fix:" -ForegroundColor Cyan
    Write-Host "    1. Copy .env.example to .env" -ForegroundColor Gray
    Write-Host "    2. Fill in your Discord credentials" -ForegroundColor Gray
    Write-Host "    3. Run: .\launch_bot.ps1" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  Or provide inline:" -ForegroundColor Cyan
    Write-Host '    .\launch_bot.ps1 -Token "BOT_TOKEN" -GuildId "GUILD_ID" -OwnerId "OWNER_ID"' -ForegroundColor Gray
    Write-Host ""
    exit 1
}

# ── Pre-flight checks ────────────────────────────────────────
Write-Host ""
Write-Host "  ╔═══════════════════════════════════════════════════╗" -ForegroundColor DarkCyan
Write-Host "  ║   S.L.A.T.E. Discord Bot Launcher                ║" -ForegroundColor DarkCyan
Write-Host "  ║   v3.0.0-stable                                  ║" -ForegroundColor DarkCyan
Write-Host "  ╚═══════════════════════════════════════════════════╝" -ForegroundColor DarkCyan
Write-Host ""

# Check discord.py
$discordPy = python -c "import discord; print(discord.__version__)" 2>$null
if ($discordPy) {
    Write-Host "  ✅ discord.py $discordPy" -ForegroundColor Green
}
else {
    Write-Host "  ❌ discord.py not installed. Run: pip install discord.py" -ForegroundColor Red
    exit 1
}

# Check Ollama
try {
    $ollamaUrl = if ($env:OLLAMA_URL) { $env:OLLAMA_URL } else { "http://127.0.0.1:11434" }
    $null = Invoke-WebRequest -Uri "$ollamaUrl/api/tags" -TimeoutSec 3 -ErrorAction Stop
    Write-Host "  ✅ Ollama reachable at $ollamaUrl" -ForegroundColor Green
}
catch {
    Write-Host "  ⚠️  Ollama not reachable (AI features will use fallback)" -ForegroundColor Yellow
}

# Kill any existing bot process
$existing = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%slate_discord_bot%'" -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "  ⚠️  Existing bot process found — stopping..." -ForegroundColor Yellow
    foreach ($p in $existing) {
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

Write-Host "  🔑 Token: SET (length=$($env:DISCORD_BOT_TOKEN.Length))" -ForegroundColor Gray
Write-Host "  🏠 Guild: $($env:DISCORD_GUILD_ID)" -ForegroundColor Gray
Write-Host "  👤 Owner: $($env:DISCORD_OWNER_ID)" -ForegroundColor Gray
Write-Host ""

# ── Launch ────────────────────────────────────────────────────
if ($Docker) {
    Write-Host "  🐳 Building and launching via Docker..." -ForegroundColor Cyan
    docker build -t slate-discord-bot:local -f docker/discord-bot/Dockerfile .
    docker run -d --name slate-discord-bot `
        -e DISCORD_BOT_TOKEN=$env:DISCORD_BOT_TOKEN `
        -e DISCORD_GUILD_ID=$env:DISCORD_GUILD_ID `
        -e DISCORD_OWNER_ID=$env:DISCORD_OWNER_ID `
        -e OLLAMA_URL="http://host.docker.internal:11434" `
        -p 8086:8086 `
        --restart unless-stopped `
        slate-discord-bot:local
    Write-Host "  ✅ Bot container started" -ForegroundColor Green
    Write-Host "     docker logs -f slate-discord-bot" -ForegroundColor Gray
}
else {
    Write-Host "  🚀 Starting SLATE Discord bot (local)..." -ForegroundColor Cyan
    Write-Host "     Press Ctrl+C to stop" -ForegroundColor DarkGray
    Write-Host ""
    python $BotScript --start
}
