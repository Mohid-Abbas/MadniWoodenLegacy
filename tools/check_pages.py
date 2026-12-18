"""Preflight the approved static output before handing it to Cloudflare Pages."""
from pathlib import Path
import argparse
import re
from release import PAGES

MAX_FILES = 20_000
MAX_BYTES = 25 * 1024 * 1024
STATIC = set(PAGES) | {"js/catalog.js", "js/collections.js", "videos.json"}
MEDIA_PATH = re.compile(r"media/(?:p[0-9a-f]{14}\.webp|v[0-9a-f]{14}\.mp4|[pv][0-9a-f]{14}-s\.webp)")


def check(root):
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Expected an exported site folder")
    found = set()
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError("Links are not allowed in the public folder")
        if path.is_dir():
            if rel not in ("media", "js"):
                raise ValueError("Unexpected directory in public folder")
            continue
        if rel not in STATIC and not MEDIA_PATH.fullmatch(rel):
            raise ValueError("Unexpected file in public folder")
        if not 0 < path.stat().st_size <= MAX_BYTES:
            raise ValueError(f"Empty file or larger than 25 MiB: {rel}. Resize it before publishing.")
        found.add(rel)
        if len(found) > MAX_FILES:
            raise ValueError("Over 20,000 files. Reduce the gallery before publishing.")
    if not STATIC <= found or not any(name.endswith("-s.webp") for name in found):
        raise ValueError("Incomplete site export")
    print(f"Cloudflare Pages preflight passed for {len(found)} static files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    check(parser.parse_args().site)
