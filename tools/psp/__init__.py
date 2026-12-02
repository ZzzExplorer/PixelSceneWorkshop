"""PixelSceneWorkshop core library.

Modules are intentionally independent from the Tiled GUI so that future
AI / scripted scene generation can reuse them directly.
"""
import sys

# The tools print Chinese progress messages; Windows consoles default to GBK,
# which would raise UnicodeEncodeError or print mojibake. Force UTF-8.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover - non-tty / redirected stream
        pass

__all__ = ["paths", "imageutil", "sheetscan", "assetsdb", "tiledio", "exportcore", "api"]
