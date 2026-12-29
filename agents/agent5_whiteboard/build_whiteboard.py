"""Agent 5: Builds board.json and interactive index.html from scenes and panels."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from agents.agent3_scenes.scene_schema import load_scene
from shared.config import ensure_data_dirs, load_config, resolve_path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
TEMPLATE_PATH = Path(__file__).resolve().parent / "template.html"


def _rel_from_whiteboard(target: Path, whiteboard_dir: Path) -> str:
    return os.path.relpath(target, whiteboard_dir).replace("\\", "/")


def collect_available_images(cfg: dict[str, Any]) -> list[str]:
    wb_dir = resolve_path(cfg["paths"]["whiteboard_dir"])
    dirs = [
        resolve_path(cfg["paths"]["panels_dir"]),
        resolve_path(cfg["paths"]["characters_images"]),
        resolve_path(cfg["paths"]["world_images"]),
    ]
    found: list[str] = []
    for d in dirs:
        if not d.exists():
            continue
        for p in sorted(d.iterdir()):
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                found.append(_rel_from_whiteboard(p, wb_dir))
    return found


def build_board(
    scene_paths: list[str | Path] | None = None,
    default_layout: str | None = None,
) -> dict[str, Any]:
    cfg = load_config()
    ensure_data_dirs(cfg)
    wb_dir = resolve_path(cfg["paths"]["whiteboard_dir"])
    scenes_dir = resolve_path(cfg["paths"]["scenes_dir"])

    if not scene_paths:
        scene_paths = sorted(scenes_dir.glob("*.json")) if scenes_dir.exists() else []

    pages: list[dict[str, Any]] = []
    page_counter = 1
    for sp in scene_paths:
        scene = load_scene(sp)

        # Split large scenes into comic pages; give full-page splash panels their own One-Image-One-Page spread.
        chunks: list[tuple[str, list[Any]]] = []
        regular_buf: list[Any] = []
        for panel in scene.panels:
            is_splash = "full-page" in panel.camera_angle.lower() or "hero splash" in panel.camera_angle.lower()
            if is_splash:
                if regular_buf:
                    chunks.append((default_layout or scene.recommended_layout or "grid-2x2", regular_buf))
                    regular_buf = []
                chunks.append(("hero-splash", [panel]))
            else:
                regular_buf.append(panel)
                if len(regular_buf) == 4:
                    chunks.append((default_layout or scene.recommended_layout or "grid-2x2", regular_buf))
                    regular_buf = []
        if regular_buf:
            layout_rem = "hero-splash" if len(regular_buf) == 1 and not default_layout else (default_layout or scene.recommended_layout or "grid-2x2")
            chunks.append((layout_rem, regular_buf))

        for chunk_layout, chunk_panels in chunks:
            slots: list[str] = []
            bubbles: list[dict[str, Any]] = []
            for p_idx, panel in enumerate(chunk_panels):
                if panel.rendered_image_path:
                    img_abs = resolve_path(panel.rendered_image_path)
                    slots.append(_rel_from_whiteboard(img_abs, wb_dir))
                else:
                    slots.append("")
                for b_idx, bubble in enumerate(panel.dialogue):
                    bubbles.append(
                        {
                            "type": bubble.type,
                            "speaker_name": bubble.speaker_name or "",
                            "text": bubble.text,
                            "x": 40 + (p_idx % 2) * 340,
                            "y": 40 + (p_idx // 2) * 460 + b_idx * 55,
                        }
                    )

            pages.append(
                {
                    "page_number": page_counter,
                    "scene_id": scene.scene_id,
                    "title": f"Page {page_counter}: {scene.title}",
                    "layout": chunk_layout,
                    "slots": slots,
                    "bubbles": bubbles,
                }
            )
            page_counter += 1

    if not pages:
        pages.append(
            {
                "page_number": 1,
                "title": "Page 1",
                "layout": default_layout or "grid-2x2",
                "slots": [],
                "bubbles": [],
            }
        )

    board = {
        "title": "ComicBookApp Whiteboard",
        "available_images": collect_available_images(cfg),
        "pages": pages,
    }

    board_json_path = wb_dir / "board.json"
    with board_json_path.open("w", encoding="utf-8") as f:
        json.dump(board, f, indent=2, ensure_ascii=False)

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    html_out = template.replace("__BOARD_JSON__", json.dumps(board, ensure_ascii=False))
    index_path = wb_dir / "index.html"
    index_path.write_text(html_out, encoding="utf-8")

    return {"board_json": str(board_json_path), "index_html": str(index_path), "pages": len(pages)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent 5 HTML5 Whiteboard Builder")
    parser.add_argument("--scene", nargs="*", default=None, help="Scene JSON path(s)")
    parser.add_argument("--layout", default=None, help="Override layout preset")
    args = parser.parse_args()
    res = build_board(scene_paths=args.scene, default_layout=args.layout)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
