# /slate-update

Update SLATE to the latest version and verify services.

## Usage
/slate-update

## Instructions

Run the SLATE update pipeline:

```powershell
.\.venv\Scripts\python.exe install_slate.py --update
```

Then verify services:
```powershell
.\.venv\Scripts\python.exe slate/slate_status.py --quick
```

Report:
1. What changed (git pull summary)
2. Dependencies updated
3. Fork sync status
4. Service health after update
