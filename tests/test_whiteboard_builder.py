"""Tests for Agent 5 HTML5 whiteboard builder."""

import json
from pathlib import Path

from agents.agent3_scenes.scene_schema import (
    DialogueBubble,
    SceneDocument,
    ScenePanel,
    save_scene,
)
from agents.agent5_whiteboard.build_whiteboard import build_board


def test_whiteboard_builds_with_hero_splash(monkeypatch, tmp_path: Path) -> None:
    wb_dir = tmp_path / "whiteboard"
    scenes_dir = tmp_path / "scenes"
    panels_dir = tmp_path / "panels"
    panels_dir.mkdir(parents=True, exist_ok=True)
    (panels_dir / "scene_001_p01.png").write_bytes(b"fake-png")

    scene_file = scenes_dir / "scene_001.json"
    save_scene(
        SceneDocument(
            scene_id="scene_001",
            title="Hero Moment",
            recommended_layout="hero-splash",
            panels=[
                ScenePanel(
                    panel_number=1,
                    visual_description="Big hero landing.",
                    rendered_image_path=str(panels_dir / "scene_001_p01.png"),
                    dialogue=[
                        DialogueBubble(
                            speaker_name="Aria",
                            type="speech",
                            text="I'm here!",
                        )
                    ],
                )
            ],
        ),
        scene_file,
    )

    fake_cfg = {
        "paths": {
            "data_dir": str(tmp_path),
            "characters_references": str(tmp_path / "refs"),
            "characters_images": str(tmp_path / "char_imgs"),
            "world_images": str(tmp_path / "world_imgs"),
            "scenes_dir": str(scenes_dir),
            "panels_dir": str(panels_dir),
            "whiteboard_dir": str(wb_dir),
            "characters_graph": str(tmp_path / "char_graph.json"),
            "world_graph": str(tmp_path / "world_graph.json"),
        }
    }
    monkeypatch.setattr("agents.agent5_whiteboard.build_whiteboard.load_config", lambda: fake_cfg)

    res = build_board(scene_paths=[scene_file])
    assert res["pages"] == 1
    html_text = Path(res["index_html"]).read_text(encoding="utf-8")
    assert "layout-hero-splash" in html_text or "hero-splash" in html_text
    board_data = json.loads(Path(res["board_json"]).read_text(encoding="utf-8"))
    assert board_data["pages"][0]["layout"] == "hero-splash"
    assert len(board_data["pages"][0]["bubbles"]) == 1
