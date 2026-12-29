"""Tests for the local ComicBookApp Studio web server."""

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from web.server import ComicStudioHandler


def test_web_server_status_and_routes() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), ComicStudioHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "has_api_key" in data
            assert "characters" in data

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "ComicBookApp Studio" in html
    finally:
        server.shutdown()
        server.server_close()
