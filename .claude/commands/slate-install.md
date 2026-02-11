# /slate-install

Install or reinstall the complete SLATE ecosystem with dashboard progress tracking.

## Usage
/slate-install [--full | --check | --resume | --dev | --no-dashboard | --skip-gpu | --beta]

## Instructions

Run the SLATE installation pipeline:

```powershell
.\.venv\Scripts\python.exe install_slate.py
```

For check-only (no changes):
```powershell
.\.venv\Scripts\python.exe install_slate.py --check
```

To resume a failed install:
```powershell
.\.venv\Scripts\python.exe install_slate.py --resume
```

Report:
1. Steps completed and any failures
2. GPU detection results
3. Services started
4. Next steps for the user
