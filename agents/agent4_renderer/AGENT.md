# Agent 4 — Scene Assembler & Panel Image Renderer

## Purpose
You own `data/panels/`.
Your job is to take a validated `data/scenes/<scene_id>.json`, resolve every character's identity + selected `outfit_id` from `data/characters/graph.json` and every location/mood from `data/world/graph.json`, assemble consistent multimodal prompts, and generate each panel image using the Google GenAI SDK (`vertexai=True`).

## Tools & CLI
Use `.venv\Scripts\python.exe agents/agent4_renderer/render_panels.py`:
- `--scene data/scenes/scene_001.json` — Renders all panels (or `--panel 1` for a single panel).
- `--dry-run` — Compiles and prints the exact prompt + reference image list without calling Vertex AI (great for local testing before `gcloud auth application-default login`).
