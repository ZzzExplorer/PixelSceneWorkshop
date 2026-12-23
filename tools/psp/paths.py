"""Project path resolution.

The project root is derived from this file location (tools/psp/paths.py).
The source asset pack location is read from configs/project.json so that the
folder can be moved without touching code.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # PixelSceneWorkshop/
TOOLS = ROOT / "tools"
CONFIGS = ROOT / "configs"
ASSETS = ROOT / "assets"
TILESETS = ASSETS / "tilesets"
FURNITURE = ASSETS / "furniture"
DECORATIONS = ASSETS / "decorations"
ITEMS = ASSETS / "items"
ANIMATION = ASSETS / "animation"
REVIEW = ASSETS / "review"
TILED = ROOT / "tiled"
TILED_TILESETS = TILED / "tilesets"
TEMPLATES = TILED / "templates"
MAPS = TILED / "maps"
EXPORTS = ROOT / "exports"
PREVIEW = ROOT / "preview"
REPORTS = ROOT / "reports"
SOURCE_ASSETS = ROOT / "source_assets"

DEFAULT_CONFIG = {
    "projectName": "PixelSceneWorkshop",
    "sourceRoot": r"D:\01-development\001-Project\Modern tiles_Free",
    "baseGrid": 16,
    "exampleSceneId": "example_house",
}

CONFIG_FILE = CONFIGS / "project.json"


def ensure_dirs() -> None:
    for p in (
        ASSETS, TILESETS, FURNITURE, DECORATIONS, ITEMS, ANIMATION, REVIEW,
        TILED, TILED_TILESETS, TEMPLATES, MAPS, EXPORTS, PREVIEW, REPORTS,
        CONFIGS, SOURCE_ASSETS,
    ):
        p.mkdir(parents=True, exist_ok=True)


def load_project_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        cfg.update(data)
    env = os.environ.get("PSP_SOURCE_ROOT")
    if env:
        cfg["sourceRoot"] = env
    return cfg


def save_project_config(cfg: dict) -> None:
    CONFIGS.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_root() -> Path:
    path = Path(load_project_config()["sourceRoot"])
    return path if path.is_absolute() else ROOT / path


def rel(p: Path | str) -> str:
    """Path relative to project root, POSIX style (for JSON output)."""
    p = Path(p)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()
