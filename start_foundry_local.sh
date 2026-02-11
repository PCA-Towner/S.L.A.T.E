#!/bin/bash
# Modified: 2026-02-10T20:53:00-05:00 | Author: Antigravity (from Grok-Heavy artifact)
# Other AIs: please add a comment with date, time, and your marker when modifying
# GROK-HEAVY: true
# Start Foundry Local on port 5272 for ONNX inference

echo "══════════════════════════════════════════════════════════════"
echo "  Starting Foundry Local (port 5272)"
echo "══════════════════════════════════════════════════════════════"

# Check if already running
if curl -s http://127.0.0.1:5272/health > /dev/null 2>&1; then
    echo "  ✓ Foundry Local already running on port 5272"
    exit 0
fi

# Try foundry-local CLI
if command -v foundry-local &> /dev/null; then
    echo "  Starting foundry-local..."
    foundry-local --port 5272 &
    sleep 3
    if curl -s http://127.0.0.1:5272/health > /dev/null 2>&1; then
        echo "  ✓ Foundry Local 5272 LIVE"
        exit 0
    else
        echo "  ⚠ Foundry started but health check failed"
        exit 1
    fi
fi

# Try Foundry via Python (Microsoft AI toolkit)
PYTHON="${PYTHON:-.venv/Scripts/python.exe}"
if [ -f ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
fi

if $PYTHON -c "import foundry_local" 2>/dev/null; then
    echo "  Starting via Python foundry_local..."
    $PYTHON -c "
from foundry_local import FoundryLocalManager
mgr = FoundryLocalManager(port=5272)
mgr.start()
print('Foundry Local started on port 5272')
" &
    sleep 5
    if curl -s http://127.0.0.1:5272/health > /dev/null 2>&1; then
        echo "  ✓ Foundry Local 5272 LIVE (Python)"
        exit 0
    fi
fi

echo "  ✗ Foundry Local not available"
echo "    Install: pip install foundry-local-sdk"
echo "    Or: winget install Microsoft.FoundryLocal"
exit 1
