"""Agent 2 CLI & helper library for managing the World-Building JSON Knowledge Graph."""

from __future__ import annotations

import argparse
import json
from typing import Any

from shared.config import ensure_data_dirs, load_config, resolve_path
from shared.genai_client import generate_image
from shared.graph_store import GraphStore


def get_world_store() -> GraphStore:
    cfg = load_config()
    ensure_data_dirs(cfg)
    return GraphStore(resolve_path(cfg["paths"]["world_graph"]), domain="world")


def upsert_world_node(
    node_id: str,
    node_type: str,
    label: str,
    attributes: dict[str, Any],
    image_paths: list[str] | None = None,
) -> dict[str, Any]:
    store = get_world_store()
    node = store.upsert_node(
        node_id=node_id,
        node_type=node_type,
        label=label,
        attributes=attributes,
        image_paths=image_paths,
    )
    store.save()
    return node.model_dump()


def link_world_nodes(
    source: str, target: str, relation: str, metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    store = get_world_store()
    edge = store.link_nodes(source, target, relation, metadata)
    store.save()
    return edge.model_dump()


def query_world_subgraph(root_ids: list[str], max_depth: int = 1) -> dict[str, Any]:
    store = get_world_store()
    return store.query_subgraph(root_ids, max_depth=max_depth)


def generate_world_art(node_id: str) -> str:
    cfg = load_config()
    store = get_world_store()
    if node_id not in store.graph.nodes:
        raise KeyError(f"World node '{node_id}' not found.")
    node = store.graph.nodes[node_id]
    art_style = cfg["defaults"]["art_style"]
    style_ref = cfg["defaults"].get("style_reference_image")
    refs = [p for p in node.image_paths if p != f"{cfg['paths']['world_images']}/{node_id}.png"]
    if style_ref and style_ref not in refs:
        refs.insert(0, style_ref)
    prompt = (
        f"Modern DC graphic novel environment concept art for {node.label} ({node.type}). "
        f"Details: {json.dumps(node.attributes)}. Style: {art_style}. "
        "Match the clean crisp ink lines and smooth vibrant cel-shading of the style reference image. "
        "No vintage crosshatching, no woodcut texture, no text or speech bubbles."
    )
    out_rel = f"{cfg['paths']['world_images']}/{node_id}.png"
    generate_image(
        prompt=prompt,
        output_path=resolve_path(out_rel),
        reference_image_paths=[resolve_path(p) for p in refs],
        aspect_ratio="16:9",
        config=cfg,
    )
    store.upsert_node(
        node_id=node_id,
        node_type=node.type,
        label=node.label,
        image_paths=[out_rel],
    )
    store.save()
    return out_rel


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent 2 World Graph CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_up = sub.add_parser("upsert-node")
    p_up.add_argument("--id", required=True)
    p_up.add_argument("--type", required=True)
    p_up.add_argument("--label", required=True)
    p_up.add_argument("--attrs", default="{}")

    p_link = sub.add_parser("link")
    p_link.add_argument("--source", required=True)
    p_link.add_argument("--target", required=True)
    p_link.add_argument("--relation", required=True)
    p_link.add_argument("--meta", default="{}")

    p_art = sub.add_parser("generate-art")
    p_art.add_argument("--id", required=True)

    p_q = sub.add_parser("query")
    p_q.add_argument("--ids", nargs="+", required=True)
    p_q.add_argument("--depth", type=int, default=1)

    args = parser.parse_args()
    if args.cmd == "upsert-node":
        res = upsert_world_node(args.id, args.type, args.label, json.loads(args.attrs))
    elif args.cmd == "link":
        res = link_world_nodes(
            args.source, args.target, args.relation, json.loads(args.meta)
        )
    elif args.cmd == "generate-art":
        res = {"generated_art": generate_world_art(args.id)}
    else:
        res = query_world_subgraph(args.ids, max_depth=args.depth)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
