"""Agent 4: Resolves character/outfit/world JSON graphs and renders comic panels."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from agents.agent1_characters.manage_characters import resolve_character_for_scene
from agents.agent2_world.manage_world import query_world_subgraph
from agents.agent3_scenes.scene_schema import SceneDocument, ScenePanel, load_scene, save_scene
from shared.config import ensure_data_dirs, load_config, resolve_path
from shared.genai_client import generate_image


EMOTIONAL_PALETTE_HINTS: dict[str, str] = {
    "happy": "bright sunlit golden-coral sky, blooming flowers, vibrant warm green leaves, uplifting glow",
    "hopeful": "warm sunrise coral and gold gradients, soft luminous highlights, gentle breeze",
    "romantic": "warm sunset peach, golden rim lighting, soft glowing bokeh and petals",
    "calm": "serene pastel sky, warm natural sunlight, peaceful balanced colors",
    "tense": "cooling slate-blue and deep teal shadows, dramatic ink contrast, narrowing light",
    "scary": "darkening forest silhouettes, stark cyan-teal and deep black shadows, ominous mood",
    "anxious": "desaturated cool indigo background, sharp angular shadows, high-contrast ink",
    "sad": "muted rainy blue-grey tones, soft diffused light, melancholic shadows",
}


def _emotion_color_directive(tone: str) -> str:
    lower = tone.lower()
    matches = [hint for key, hint in EMOTIONAL_PALETTE_HINTS.items() if key in lower]
    if matches:
        return "; ".join(matches)
    return f"background palette and lighting dynamically shift to match '{tone}'"


def compile_panel_spec(
    scene: SceneDocument,
    panel: ScenePanel,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the visual prompt and multimodal reference image list for one panel."""
    config = cfg or load_config()
    defaults = config.get("defaults", {})
    art_style = defaults.get("art_style", "modern graphic novel")
    style_ref = defaults.get("style_reference_image")

    char_descriptions: list[str] = []
    reference_images: list[str] = []
    if style_ref:
        reference_images.append(style_ref)

    for char_entry in panel.characters_present:
        resolved = resolve_character_for_scene(
            char_entry.character_id, char_entry.outfit_id
        )
        c_node = resolved["character"]
        o_node = resolved["outfit"] or {}

        reference_images.extend(c_node.get("image_paths", []))
        reference_images.extend(o_node.get("image_paths", []))

        char_descriptions.append(
            f"{c_node['label']} (identity: {json.dumps(c_node.get('attributes', {}))}; "
            f"wearing {o_node.get('label', 'default outfit')}: {json.dumps(o_node.get('attributes', {}))}; "
            f"action: {char_entry.action}; emotion: {char_entry.emotion})"
        )

    loc_ids = [panel.location_id] if panel.location_id else scene.world_location_ids
    world_sub = query_world_subgraph([lid for lid in loc_ids if lid], max_depth=1)
    for w_node in world_sub.get("nodes", {}).values():
        reference_images.extend(w_node.get("image_paths", []))

    dedup_refs = list(dict.fromkeys(reference_images))

    tone = panel.emotional_tone or scene.emotional_setting
    color_directive = _emotion_color_directive(tone)

    prompt = (
        f"Comic book panel illustration. Style: {art_style}. "
        f"Camera: {panel.camera_angle}. "
        f"Emotional tone & color script: {tone} ({color_directive}). "
        f"Scene action: {panel.visual_description}. "
        f"Characters: {' | '.join(char_descriptions) if char_descriptions else 'none'}. "
        f"World context: {json.dumps(world_sub.get('nodes', {}))}. "
        "Do NOT render speech bubbles or text inside the image; leave clean composition space for lettering."
    )

    out_rel = f"{config['paths']['panels_dir']}/{scene.scene_id}_p{panel.panel_number:02d}.png"
    return {
        "panel_number": panel.panel_number,
        "prompt": prompt,
        "reference_images": dedup_refs,
        "aspect_ratio": panel.aspect_ratio,
        "output_path": out_rel,
    }


def render_scene(
    scene_path: str | Path,
    panel_number: int | None = None,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    cfg = load_config()
    ensure_data_dirs(cfg)
    scene = load_scene(scene_path)
    results: list[dict[str, Any]] = []

    for panel in scene.panels:
        if panel_number is not None and panel.panel_number != panel_number:
            continue
        spec = compile_panel_spec(scene, panel, cfg)
        if not dry_run:
            generate_image(
                prompt=spec["prompt"],
                output_path=resolve_path(spec["output_path"]),
                reference_image_paths=[resolve_path(p) for p in spec["reference_images"]],
                aspect_ratio=spec["aspect_ratio"],
                config=cfg,
            )
            panel.rendered_image_path = spec["output_path"]
        results.append(spec)

    if not dry_run:
        save_scene(scene, scene_path)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent 4 Scene Panel Renderer")
    parser.add_argument("--scene", required=True, help="Path to scene_XXX.json")
    parser.add_argument("--panel", type=int, default=None, help="Optional single panel number")
    parser.add_argument("--dry-run", action="store_true", help="Compile prompts without calling API")
    args = parser.parse_args()

    out = render_scene(args.scene, panel_number=args.panel, dry_run=args.dry_run)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
