"""Agent 1 CLI & helper library for managing the Character JSON Knowledge Graph."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from shared.config import ensure_data_dirs, load_config, resolve_path
from shared.genai_client import analyze_reference_images, generate_image
from shared.graph_store import GraphStore

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def get_character_store() -> GraphStore:
    cfg = load_config()
    ensure_data_dirs(cfg)
    return GraphStore(resolve_path(cfg["paths"]["characters_graph"]), domain="characters")


def upsert_character(
    char_id: str,
    name: str,
    attributes: dict[str, Any],
    image_paths: list[str] | None = None,
) -> dict[str, Any]:
    store = get_character_store()
    node = store.upsert_node(
        node_id=char_id,
        node_type="character",
        label=name,
        attributes=attributes,
        image_paths=image_paths,
    )
    store.save()
    return node.model_dump()


def add_outfit(
    char_id: str,
    outfit_id: str,
    label: str,
    attributes: dict[str, Any],
    is_default: bool = False,
    context: str = "general",
    image_paths: list[str] | None = None,
) -> dict[str, Any]:
    store = get_character_store()
    if char_id not in store.graph.nodes:
        raise KeyError(f"Character '{char_id}' does not exist.")
    outfit_node = store.upsert_node(
        node_id=outfit_id,
        node_type="outfit",
        label=label,
        attributes=attributes,
        image_paths=image_paths,
    )
    edge = store.link_nodes(
        source=char_id,
        target=outfit_id,
        relation="WEARS",
        metadata={"is_default": is_default, "context": context},
    )
    store.save()
    return {"outfit": outfit_node.model_dump(), "edge": edge.model_dump()}


def resolve_character_for_scene(
    char_id: str, outfit_id: str | None = None
) -> dict[str, Any]:
    """Return compact character identity, chosen outfit (or default), and voice node."""
    store = get_character_store()
    if char_id not in store.graph.nodes:
        raise KeyError(f"Character '{char_id}' not found.")

    char_node = store.graph.nodes[char_id].model_dump()
    wears = store.get_neighbors(char_id, relation="WEARS", direction="out")
    selected_outfit = None
    for edge, node in wears:
        if outfit_id and node.id == outfit_id:
            selected_outfit = node.model_dump()
            break
        if not outfit_id and edge.metadata.get("is_default"):
            selected_outfit = node.model_dump()
            break
    if not selected_outfit and wears and not outfit_id:
        selected_outfit = wears[0][1].model_dump()

    voices = [
        node.model_dump()
        for _, node in store.get_neighbors(char_id, relation="SPEAKS_LIKE", direction="out")
    ]
    return {
        "character": char_node,
        "outfit": selected_outfit,
        "voices": voices,
    }


def ingest_references(char_id: str, analyze: bool = False) -> dict[str, Any]:
    cfg = load_config()
    ref_dir = resolve_path(cfg["paths"]["characters_references"]) / char_id
    ref_dir.mkdir(parents=True, exist_ok=True)
    found = [
        str(p.relative_to(resolve_path("."))).replace("\\", "/")
        for p in sorted(ref_dir.iterdir())
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    ]
    store = get_character_store()
    if char_id not in store.graph.nodes:
        raise KeyError(f"Character '{char_id}' not found.")

    extracted: dict[str, Any] = {}
    if analyze and found:
        prompt = (
            "Analyze these character reference images and return JSON with keys: "
            "face, hair, build, skin_tone, distinctive_features, suggested_art_style."
        )
        extracted = analyze_reference_images([resolve_path(p) for p in found], prompt, cfg)

    node = store.upsert_node(
        node_id=char_id,
        node_type="character",
        label=store.graph.nodes[char_id].label,
        attributes=extracted,
        image_paths=found,
    )
    store.save()
    return {"character": node.model_dump(), "references_found": found}


def generate_character_sheet(char_id: str, outfit_id: str | None = None) -> str:
    cfg = load_config()
    resolved = resolve_character_for_scene(char_id, outfit_id)
    char = resolved["character"]
    outfit = resolved["outfit"] or {}
    out_rel = f"{cfg['paths']['characters_images']}/{char_id}.png"
    refs = [
        p for p in (list(char.get("image_paths", [])) + list(outfit.get("image_paths", [])))
        if p != out_rel
    ]
    art_style = char.get("attributes", {}).get(
        "art_style", cfg["defaults"]["art_style"]
    )
    prompt = (
        f"Comic book character reference sheet of {char['label']}. "
        f"Identity traits: {json.dumps(char.get('attributes', {}))}. "
        f"Wearing: {json.dumps(outfit.get('attributes', {}))}. "
        f"Style: {art_style}. Clean neutral background, front and 3/4 view. "
        "Match the exact facial likeness and skin tone of the reference photo. "
        "Do NOT include any text, titles, labels, or trait boxes in the image."
    )
    generate_image(
        prompt=prompt,
        output_path=resolve_path(out_rel),
        reference_image_paths=[resolve_path(p) for p in refs],
        config=cfg,
    )
    store = get_character_store()
    store.upsert_node(
        node_id=char_id,
        node_type="character",
        label=char["label"],
        image_paths=[out_rel],
    )
    store.save()
    return out_rel


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent 1 Character Graph CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_char = sub.add_parser("upsert-character")
    p_char.add_argument("--id", required=True)
    p_char.add_argument("--name", required=True)
    p_char.add_argument("--attrs", default="{}")

    p_out = sub.add_parser("add-outfit")
    p_out.add_argument("--char-id", required=True)
    p_out.add_argument("--outfit-id", required=True)
    p_out.add_argument("--label", required=True)
    p_out.add_argument("--attrs", default="{}")
    p_out.add_argument("--default", action="store_true")
    p_out.add_argument("--context", default="general")

    p_ref = sub.add_parser("ingest-references")
    p_ref.add_argument("--char-id", required=True)
    p_ref.add_argument("--analyze", action="store_true")

    p_sheet = sub.add_parser("generate-sheet")
    p_sheet.add_argument("--char-id", required=True)
    p_sheet.add_argument("--outfit-id", default=None)

    p_q = sub.add_parser("query")
    p_q.add_argument("--char-id", required=True)
    p_q.add_argument("--outfit-id", default=None)

    args = parser.parse_args()
    if args.cmd == "upsert-character":
        res = upsert_character(args.id, args.name, json.loads(args.attrs))
    elif args.cmd == "add-outfit":
        res = add_outfit(
            args.char_id,
            args.outfit_id,
            args.label,
            json.loads(args.attrs),
            is_default=args.default,
            context=args.context,
        )
    elif args.cmd == "ingest-references":
        res = ingest_references(args.char_id, analyze=args.analyze)
    elif args.cmd == "generate-sheet":
        res = {"generated_sheet": generate_character_sheet(args.char_id, args.outfit_id)}
    else:
        res = resolve_character_for_scene(args.char_id, args.outfit_id)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
