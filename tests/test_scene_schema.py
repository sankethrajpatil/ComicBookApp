"""Tests for Agent 3 scene schema and Agent 4 dry-run prompt compilation."""

from pathlib import Path

from agents.agent3_scenes.scene_schema import (
    CharacterInPanel,
    DialogueBubble,
    SceneDocument,
    ScenePanel,
    load_scene,
    save_scene,
)


def test_scene_roundtrip(tmp_path: Path) -> None:
    scene = SceneDocument(
        scene_id="scene_001",
        title="Rooftop Confrontation",
        world_location_ids=["loc_rooftop"],
        character_journey="Aria shifts from doubt to resolve.",
        emotional_setting="tense, rain-soaked",
        recommended_layout="hero-splash",
        panels=[
            ScenePanel(
                panel_number=1,
                location_id="loc_rooftop",
                camera_angle="low-angle wide shot",
                visual_description="Aria stands on the edge of the skyscraper in battle armor.",
                emotional_tone="determined",
                characters_present=[
                    CharacterInPanel(
                        character_id="char_aria",
                        outfit_id="outfit_aria_armor",
                        action="draws plasma blade",
                        emotion="fierce",
                    )
                ],
                dialogue=[
                    DialogueBubble(
                        speaker_id="char_aria",
                        speaker_name="Aria",
                        type="speech",
                        text="This ends tonight.",
                    )
                ],
            )
        ],
    )
    out = save_scene(scene, tmp_path / "scene_001.json")
    loaded = load_scene(out)
    assert loaded.scene_id == "scene_001"
    assert loaded.panels[0].characters_present[0].outfit_id == "outfit_aria_armor"
    assert loaded.panels[0].dialogue[0].text == "This ends tonight."
