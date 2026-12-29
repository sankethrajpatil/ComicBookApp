"""Pydantic schema and validator CLI for Agent 3 scene JSON files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class CharacterInPanel(BaseModel):
    """A character appearing in a panel with an optional specific outfit_id."""

    character_id: str
    outfit_id: str | None = None
    action: str = ""
    emotion: str = ""


class DialogueBubble(BaseModel):
    """A single speech, thought, caption, or SFX element for a panel."""

    speaker_id: str | None = None
    speaker_name: str | None = None
    type: Literal["speech", "thought", "caption", "sfx"] = "speech"
    text: str


class ScenePanel(BaseModel):
    """One comic panel within a scene."""

    panel_number: int
    location_id: str | None = None
    camera_angle: str = "medium shot"
    visual_description: str
    emotional_tone: str = ""
    characters_present: list[CharacterInPanel] = Field(default_factory=list)
    dialogue: list[DialogueBubble] = Field(default_factory=list)
    aspect_ratio: str = "3:4"
    rendered_image_path: str | None = None


class SceneDocument(BaseModel):
    """Root JSON structure for data/scenes/scene_XXX.json."""

    scene_id: str
    title: str
    world_location_ids: list[str] = Field(default_factory=list)
    character_journey: str = ""
    emotional_setting: str = ""
    recommended_layout: str = "grid-2x2"
    panels: list[ScenePanel] = Field(default_factory=list)


def load_scene(path: str | Path) -> SceneDocument:
    with Path(path).open("r", encoding="utf-8") as f:
        return SceneDocument.model_validate(json.load(f))


def save_scene(scene: SceneDocument, path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        json.dump(scene.model_dump(), f, indent=2, ensure_ascii=False)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a scene JSON file")
    parser.add_argument("--validate", required=True, help="Path to scene_XXX.json")
    args = parser.parse_args()
    doc = load_scene(args.validate)
    print(json.dumps({"valid": True, "scene_id": doc.scene_id, "panels": len(doc.panels)}, indent=2))


if __name__ == "__main__":
    main()
