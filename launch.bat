@echo off
echo Starting ComicBookApp Studio...
if not exist ".venv" (
    python -m venv .venv
    .venv\Scripts\pip.exe install -e ".[dev]"
)
if not exist ".env" (
    copy .env.example .env
)
start "" http://127.0.0.1:8765
.venv\Scripts\python.exe web/server.py
