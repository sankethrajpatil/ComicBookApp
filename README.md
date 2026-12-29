# ComicBookApp

A JSON-first, multi-agent Comic Book creation studio powered by the **Google GenAI SDK** (`gemini-2.5-flash-image`), **Knowledge Graphs**, and an **Interactive HTML5 Comic Whiteboard**.

## Architecture

- **Agent 1 — Characters (`agents/agent1_characters/`)**: Builds `data/characters/graph.json` with character identity, multiple costumes (`Outfit` nodes + `WEARS` edges), voice profiles, props, and multimodal reference-image character sheets.
- **Agent 2 — World Building (`agents/agent2_world/`)**: Builds `data/world/graph.json` for locations, eras, magic/physics rules, moods, and concept art.
- **Agent 3 — Scene Context & Dialogue (`agents/agent3_scenes/`)**: Captures optional character/emotional journey context, crafts character-authentic dialogue via the Dialogue Sub-agent, and outputs validated `scene_XXX.json` scripts.
- **Agent 4 — Panel Renderer (`agents/agent4_renderer/`)**: Resolves character/outfit/world subgraphs + multimodal references and renders panels using a dynamic emotional color-script.
- **Agent 5 — Interactive HTML5 Whiteboard (`agents/agent5_whiteboard/`)**: Multi-page comic layout editor supporting **One-Image-One-Page** hero splashes, 2×2, 3-strip, 4-action, 6-panel, and splash+insets layouts, drag-and-drop panels, editable speech/thought/caption/SFX bubbles, and PDF print/export.

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
copy .env.example .env   # Add your GEMINI_API_KEY
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe web/server.py   # Open http://127.0.0.1:8765
```
