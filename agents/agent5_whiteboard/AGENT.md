# Agent 5 — Interactive HTML5 Comic Whiteboard

## Purpose
You own `data/whiteboard/index.html` and `data/whiteboard/board.json`.
Your job is to assemble rendered panel images (`data/panels/`) and scene dialogue (`data/scenes/`) into an interactive HTML5 comic whiteboard supporting **page-by-page** assembly and **full comic book** printing/export.

## Supported Panel Layouts
- `hero-splash`: **One Image One Page** (for big hero moments)
- `grid-2x2`: 2x2 Classic Grid (4 panels)
- `strip-3`: 3-Panel Strip
- `action-4`: 4-Panel Dynamic Action (asymmetric)
- `classic-6`: 6-Panel Standard Page
- `splash-insets`: Splash + 2 Inset Panels

## Tools & CLI
Use `.venv\Scripts\python.exe agents/agent5_whiteboard/build_whiteboard.py`:
- `--scene data/scenes/scene_001.json` (optional; scans all scenes & `data/panels/` if omitted)
- `--layout hero-splash|grid-2x2|strip-3|action-4|classic-6|splash-insets`
