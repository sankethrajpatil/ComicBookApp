# ComicBookApp

> **Turn 2 photos and an idea into a printable comic book PDF or film storyboard—with consistent characters, multi-costume JSON graphs, and an interactive HTML5 whiteboard.**

## Demos

### Filmmaker Pre-Vis & Storyboard Workflow
![Filmmaker Pre-Vis Demo](assets/demo_filmmaker.gif)

### 5-Minute Personalized Gift Comic Workflow
![5-Minute Gift Comic Demo](assets/demo_gift.gif)

---

## 30-Second Preview (No API Key Needed)

Open [`examples/demo_comic/whiteboard/index.html`](examples/demo_comic/whiteboard/index.html) directly in your browser to test the interactive comic whiteboard (drag/drop panels, edit speech bubbles, switch between `2x2` and `One-Image-One-Page` hero splash, or print to PDF).

---

## 1-Command Launch (Web Studio)

- **Windows**: Double-click `launch.bat` (or run `.\launch.bat`)
- **macOS / Linux**: Run `./launch.sh`

This automatically sets up `.venv`, creates `.env` from `.env.example`, starts the Web Studio at `http://127.0.0.1:8765`, and opens your browser.

---

## Architecture

- **Agent 1 — Characters (`agents/agent1_characters/`)**: Builds `data/characters/graph.json` with character identity, multiple costumes (`Outfit` nodes + `WEARS` edges), voice profiles, props, and multimodal reference-image character sheets.
- **Agent 2 — World Building (`agents/agent2_world/`)**: Builds `data/world/graph.json` for locations, eras, magic/physics rules, moods, and concept art.
- **Agent 3 — Scene Context & Dialogue (`agents/agent3_scenes/`)**: Captures optional character/emotional journey context, crafts character-authentic dialogue via the Dialogue Sub-agent, and outputs validated `scene_XXX.json` scripts.
- **Agent 4 — Panel Renderer (`agents/agent4_renderer/`)**: Resolves character/outfit/world subgraphs + multimodal references and renders panels using a dynamic emotional color-script.
- **Agent 5 — Interactive HTML5 Whiteboard (`agents/agent5_whiteboard/`)**: Multi-page comic layout editor supporting **One-Image-One-Page** hero splashes, 2×2, 3-strip, 4-action, 6-panel, and splash+insets layouts, drag-and-drop panels, editable speech/thought/caption/SFX bubbles, live server-side saving, and PDF print/export.

## Developer Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
copy .env.example .env   # Add your GEMINI_API_KEY
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe web/server.py
```
