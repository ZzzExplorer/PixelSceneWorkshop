#!/usr/bin/env python3
"""Tiny HTTP JSON endpoint around the scene API (optional, for AI tooling).

    python tools/api_server.py --port 8018
    POST /command   body: {"command": "assets", "args": {"category": "Furniture"}}
    GET  /assets?category=Furniture
    GET  /health

The same code path as tools/scene_api.py is used, so nothing is duplicated.
"""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from psp import paths  # noqa: E402
from psp.api import SceneAPI  # noqa: E402


def run_command(name: str, a: dict) -> dict:
    if name == "assets":
        res = SceneAPI.query_assets(category=a.get("category"), tags=a.get("tags") or [],
                                    text=a.get("text"), limit=int(a.get("limit", 30)))
        return {"assets": [{"assetId": x["assetId"], "name": x["name"], "category": x["category"],
                            "tags": x["tags"], "width": x["width"], "height": x["height"]} for x in res]}
    if name == "asset":
        return {"asset": SceneAPI.get_asset(a["id"])}
    if name == "create_room":
        w, h, m = int(a["w"]), int(a["h"]), int(a.get("margin", 2))
        api = SceneAPI.create(a["id"], a.get("name") or a["id"], w + 2 * m, h + 2 * m)
        api.fill_floor(m, m, m + w - 1, m + h - 1, a.get("floor", "floor_brick_red"))
        api.add_wall_band(0, 0, w + 2 * m - 1, a.get("wall", "wall_terracotta"))
        api.add_wall_column(0, 0, h + 2 * m - 1, a.get("wall", "wall_terracotta"))
        api.add_wall_column(w + 2 * m - 2, 0, h + 2 * m - 1, a.get("wall", "wall_terracotta"))
        p = paths.MAPS / f"{a['id']}.tmx"
        api.save(p)
        return {"map": paths.rel(p), "validate": api.validate()}
    if name == "list":
        api = SceneAPI.load(paths.ROOT / a["map"])
        return {"objects": api.list_objects(layer=a.get("layer"))}
    if name == "validate":
        api = SceneAPI.load(paths.ROOT / a["map"])
        return api.validate()
    raise KeyError(f"unknown command {name}")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/health":
            return self._send(200, {"ok": True})
        if u.path == "/assets":
            args = {k: v[0] for k, v in q.items()}
            args["tags"] = q.get("tags", [])
            return self._send(200, run_command("assets", args))
        return self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            result = run_command(payload.get("command", ""), payload.get("args", {}))
            return self._send(200, result)
        except Exception as exc:  # noqa: BLE001
            return self._send(400, {"error": str(exc)})

    def log_message(self, fmt, *args):  # quiet
        pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8018)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"[api] http://127.0.0.1:{args.port}  (GET /health, GET /assets, POST /command)")
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
