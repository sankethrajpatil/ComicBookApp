"""Shared configuration loader and path helpers for ComicBookApp."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load config.json from disk."""
    path = config_path or DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_path(relative_or_abs: str | Path) -> Path:
    """Resolve a path relative to PROJECT_ROOT if not already absolute."""
    p = Path(relative_or_abs)
    return p if p.is_absolute() else PROJECT_ROOT / p


def ensure_data_dirs(config: dict[str, Any] | None = None) -> None:
    """Ensure all standard data directories exist."""
    cfg = config or load_config()
    paths = cfg.get("paths", {})
    dir_keys = [
        "data_dir",
        "characters_references",
        "characters_images",
        "world_images",
        "scenes_dir",
        "panels_dir",
        "whiteboard_dir",
    ]
    for key in dir_keys:
        if key in paths:
            resolve_path(paths[key]).mkdir(parents=True, exist_ok=True)
    for graph_key in ("characters_graph", "world_graph"):
        if graph_key in paths:
            resolve_path(paths[graph_key]).parent.mkdir(parents=True, exist_ok=True)
