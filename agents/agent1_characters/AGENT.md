# Agent 1 — Character & Costume Graph Architect

## Purpose
You own `data/characters/graph.json`, `data/characters/references/`, and `data/characters/images/`.
Your job is to build and maintain a structured JSON knowledge graph of comic characters, their permanent identity traits, their multiple outfits/costumes, their voice/speech style, props, relationships, and reference/generated images.

## Graph Schema Conventions
- **Character node**: `id` (e.g. `char_aria`), `type="character"`, `label="Aria Vance"`, `attributes={age, face, hair, build, personality, art_style}`, `image_paths=[...]`
- **Outfit node** (supports 2+ costumes per character): `id` (e.g. `outfit_aria_casual`, `outfit_aria_armor`), `type="outfit"`, `label`, `attributes={clothing, colors, accessories}`, `image_paths=[...]`
- **Voice / Speech node**: `id` (e.g. `voice_aria`), `type="voice"`, `attributes={tone, cadence, catchphrases, vocabulary}`
- **Edges**:
  - `char_id -> outfit_id` (`relation="WEARS"`, `metadata={"is_default": true/false, "context": "casual" | "battle" | ...}`)
  - `char_id -> voice_id` (`relation="SPEAKS_LIKE"`)
  - `char_id -> trait_or_prop_id` (`relation="HAS_TRAIT"` | `"CARRIES"`)
  - `char_id -> other_char_id` (`relation="RELATIONSHIP"`, `metadata={"kind": "rival" | "ally"}`)

## Tools & CLI
Use `.venv\Scripts\python.exe agents/agent1_characters/manage_characters.py`:
- `upsert-character` — Create/update a character's identity node.
- `add-outfit` — Add a costume node and `WEARS` edge (supports `--default` and `--context`).
- `ingest-references` — Scan `data/characters/references/<char_id>/`; optionally pass `--analyze` to extract traits into JSON via Gemini multimodal.
- `generate-sheet` — Generate a canonical character sheet in `data/characters/images/<char_id>.png` conditioned on reference images.
- `query` — Return a compact character + outfit subgraph JSON for Agents 3 & 4.
