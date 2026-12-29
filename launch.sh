#!/usr/bin/env bash
set -e
echo "Starting ComicBookApp Studio..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -e ".[dev]"
fi
if [ ! -f ".env" ]; then
  cp .env.example .env
fi
(sleep 1 && (xdg-open http://127.0.0.1:8765 2>/dev/null || open http://127.0.0.1:8765 2>/dev/null || true)) &
.venv/bin/python web/server.py
