"""Lightweight local HTTP server wrapping ComicBookApp Agents 1-5."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from agents.agent1_characters.manage_characters import (
    add_outfit,
    generate_character_sheet,
    get_character_store,
    upsert_character,
)
from agents.agent2_world.manage_world import (
    generate_world_art,
    get_world_store,
    upsert_world_node,
)
from agents.agent3_scenes.scene_schema import SceneDocument, load_scene, save_scene
from agents.agent4_renderer.render_panels import render_scene
from agents.agent5_whiteboard.build_whiteboard import TEMPLATE_PATH, build_board
from shared.config import PROJECT_ROOT, ensure_data_dirs, load_config, resolve_path
from shared.genai_client import _load_dotenv

WEB_DIR = Path(__file__).resolve().parent


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0"))
    raw = handler.rfile.read(length) if length > 0 else b"{}"
    return json.loads(raw.decode("utf-8"))


def _send_json(handler: BaseHTTPRequestHandler, data: Any, status: int = 200) -> None:
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _send_file(handler: BaseHTTPRequestHandler, path: Path) -> None:
    if not path.exists() or not path.is_file():
        handler.send_error(HTTPStatus.NOT_FOUND, "File not found")
        return
    ctype, _ = mimetypes.guess_type(str(path))
    data = path.read_bytes()
    handler.send_response(HTTPStatus.OK)
    handler.send_header("Content-Type", ctype or "application/octet-stream")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class ComicStudioHandler(BaseHTTPRequestHandler):
    """REST + static file handler for ComicBookApp Studio."""

    def log_message(self, format: str, *args: Any) -> None:  # pragma: no cover
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        req_path = unquote(parsed.path)

        if req_path in ("/", "/index.html"):
            return _send_file(self, WEB_DIR / "index.html")

        if req_path == "/whiteboard":
            wb_index = resolve_path(load_config()["paths"]["whiteboard_dir"]) / "index.html"
            if not wb_index.exists():
                build_board()
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/data/whiteboard/index.html")
            self.end_headers()
            return

        if req_path.startswith("/data/"):
            target = (PROJECT_ROOT / req_path.lstrip("/")).resolve()
            data_root = resolve_path(load_config()["paths"]["data_dir"]).resolve()
            if data_root not in target.parents and target != data_root:
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            return _send_file(self, target)

        if req_path == "/api/status":
            _load_dotenv()
            cfg = load_config()
            ensure_data_dirs(cfg)
            char_store = get_character_store()
            world_store = get_world_store()
            scenes_dir = resolve_path(cfg["paths"]["scenes_dir"])
            panels_dir = resolve_path(cfg["paths"]["panels_dir"])
            return _send_json(
                self,
                {
                    "has_api_key": bool(os.environ.get("GEMINI_API_KEY")),
                    "gcp_project": cfg.get("gcp", {}).get("project_id"),
                    "characters": sum(
                        1 for n in char_store.graph.nodes.values() if n.type == "character"
                    ),
                    "world_nodes": len(world_store.graph.nodes),
                    "scenes": len(list(scenes_dir.glob("*.json"))) if scenes_dir.exists() else 0,
                    "panels": len(list(panels_dir.glob("*.png"))) if panels_dir.exists() else 0,
                },
            )

        if req_path == "/api/characters":
            return _send_json(self, get_character_store().graph.model_dump())

        if req_path == "/api/world":
            return _send_json(self, get_world_store().graph.model_dump())

        if req_path == "/api/scenes":
            scenes_dir = resolve_path(load_config()["paths"]["scenes_dir"])
            items = []
            if scenes_dir.exists():
                for sp in sorted(scenes_dir.glob("*.json")):
                    items.append(load_scene(sp).model_dump())
            return _send_json(self, {"scenes": items})

        self.send_error(HTTPStatus.NOT_FOUND, f"Unknown route: {req_path}")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        req_path = unquote(parsed.path)
        try:
            body = _read_json_body(self)

            if req_path == "/api/config/key":
                key = (body.get("api_key") or "").strip()
                if not key:
                    return _send_json(self, {"error": "api_key is required"}, 400)
                env_path = PROJECT_ROOT / ".env"
                env_path.write_text(f"GEMINI_API_KEY={key}\n", encoding="utf-8")
                os.environ["GEMINI_API_KEY"] = key
                return _send_json(self, {"saved": True})

            if req_path == "/api/characters":
                char_id = body["id"]
                node = upsert_character(
                    char_id, body["name"], body.get("attributes", {})
                )
                if body.get("outfit_id"):
                    add_outfit(
                        char_id,
                        body["outfit_id"],
                        body.get("outfit_label", "Default Outfit"),
                        body.get("outfit_attributes", {}),
                        is_default=True,
                    )
                return _send_json(self, {"character": node})

            if req_path == "/api/characters/upload":
                char_id = body["char_id"]
                filename = Path(body["filename"]).name
                b64 = body["data_base64"].split(",", 1)[-1]
                cfg = load_config()
                ref_dir = resolve_path(cfg["paths"]["characters_references"]) / char_id
                ref_dir.mkdir(parents=True, exist_ok=True)
                out_file = ref_dir / filename
                out_file.write_bytes(base64.b64decode(b64))
                rel_path = str(out_file.relative_to(PROJECT_ROOT)).replace("\\", "/")
                store = get_character_store()
                if char_id in store.graph.nodes:
                    c = store.graph.nodes[char_id]
                    store.upsert_node(char_id, c.type, c.label, image_paths=[rel_path])
                    store.save()
                return _send_json(self, {"uploaded": rel_path})

            if req_path == "/api/characters/generate":
                out_rel = generate_character_sheet(body["char_id"], body.get("outfit_id"))
                return _send_json(self, {"generated_sheet": out_rel})

            if req_path == "/api/world":
                node = upsert_world_node(
                    body["id"],
                    body.get("type", "location"),
                    body["label"],
                    body.get("attributes", {}),
                )
                return _send_json(self, {"node": node})

            if req_path == "/api/world/generate":
                out_rel = generate_world_art(body["id"])
                return _send_json(self, {"generated_art": out_rel})

            if req_path == "/api/scenes":
                doc = SceneDocument.model_validate(body)
                scenes_dir = resolve_path(load_config()["paths"]["scenes_dir"])
                saved = save_scene(doc, scenes_dir / f"{doc.scene_id}.json")
                return _send_json(self, {"saved": str(saved), "scene_id": doc.scene_id})

            if req_path == "/api/scenes/render":
                scenes_dir = resolve_path(load_config()["paths"]["scenes_dir"])
                scene_file = scenes_dir / f"{body['scene_id']}.json"
                res = render_scene(
                    scene_file,
                    panel_number=body.get("panel_number"),
                    dry_run=bool(body.get("dry_run", False)),
                )
                return _send_json(self, {"rendered": res})

            if req_path == "/api/whiteboard/build":
                res = build_board(default_layout=body.get("layout"))
                return _send_json(self, res)

            if req_path == "/api/whiteboard/save":
                wb_dir = resolve_path(load_config()["paths"]["whiteboard_dir"])
                wb_dir.mkdir(parents=True, exist_ok=True)
                board_json_path = wb_dir / "board.json"
                board_json_path.write_text(
                    json.dumps(body, indent=2, ensure_ascii=False), encoding="utf-8"
                )
                template = TEMPLATE_PATH.read_text(encoding="utf-8")
                (wb_dir / "index.html").write_text(
                    template.replace("__BOARD_JSON__", json.dumps(body, ensure_ascii=False)),
                    encoding="utf-8",
                )
                return _send_json(self, {"saved": True})

            self.send_error(HTTPStatus.NOT_FOUND, f"Unknown route: {req_path}")
        except Exception as exc:  # noqa: BLE001
            _send_json(self, {"error": str(exc)}, 500)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    ensure_data_dirs()
    server = ThreadingHTTPServer((host, port), ComicStudioHandler)
    print(f"ComicBookApp Studio running at http://{host}:{port}")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="ComicBookApp Local Web Studio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    run_server(args.host, args.port)


if __name__ == "__main__":
    main()
