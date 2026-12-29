---
name: comic-orchestrator
description: Coordinates the 5-agent ComicBookApp pipeline (Characters, World, Scenes + Dialogue Sub-agent, Panel Renderer, HTML5 Whiteboard) with step-by-step user confirmation gates and token-efficient model routing.
---

# ComicBookApp Multi-Agent Orchestrator

Follow this strict **step-by-step confirmation workflow** when creating a comic:

1. **Stage 1 — Characters (Agent 1: `agents/agent1_characters/AGENT.md`)**
   - Recommended `invoke_subagent` Model: `flash` (use `inherit` only for complex multi-character lore).
   - Build `data/characters/graph.json`, support 2+ costumes via `WEARS` edges + `Outfit` nodes, ingest user reference images from `data/characters/references/<char_id>/`, and generate character sheets in `data/characters/images/`.
   - **GATE**: Show the user the character details/images and **confirm the characters look okay** before proceeding.

2. **Stage 2 — World Building (Agent 2: `agents/agent2_world/AGENT.md`)**
   - Recommended `invoke_subagent` Model: `flash`.
   - Build `data/world/graph.json` and optional concept art in `data/world/images/`.
   - **GATE**: Show the user the world details/art and **confirm the world looks okay** before proceeding.

3. **Stage 3 — Scene by Scene -> Chapter by Chapter (Agent 3 + Dialogue Sub-agent + Agent 4)**
   - Recommended `invoke_subagent` Model:
     - Agent 3 (`agents/agent3_scenes/AGENT.md`): `inherit` (or `flash` for simple scenes).
     - Agent 3 Dialogue Sub-agent (`agents/agent3_scenes/dialogue_subagent.md`): `flash`.
     - Agent 4 (`agents/agent4_renderer/AGENT.md`): `flash` (runs deterministic `render_panels.py` + Vertex AI image generation).
   - Gather optional scene context (accept whatever the user provides, smartly infer the rest without ever assuming the user doesn't know).
   - Pass **only** compact subgraphs (`manage_characters.py query` & `manage_world.py query`) to minimize tokens.
   - Generate and confirm **one scene at a time**, then group confirmed scenes into **chapters**.

4. **Stage 4 — Page by Page -> Whole Comic Book (Agent 5: `agents/agent5_whiteboard/AGENT.md`)**
   - Recommended `invoke_subagent` Model: `flash`.
   - Run `build_whiteboard.py` to generate `data/whiteboard/index.html` and `board.json`.
   - Confirm each page (including `hero-splash` One-Image-One-Page hero moments), then assemble/print the whole comic book.
