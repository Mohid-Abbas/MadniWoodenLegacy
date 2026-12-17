"""Export full-size gallery files in category folders suitable for Drive."""
import argparse
from pathlib import Path
import hashlib
from collections import Counter
from tempfile import TemporaryDirectory
from media_tools import load_catalog, MEDIA
from release import validate, stage_media


def export_folder(destination):
    catalog = load_catalog()
    keys = validate(catalog, MEDIA)
    with TemporaryDirectory() as tmp:
        stage_media(keys, Path(tmp))
        copy_verified(destination, catalog, Path(tmp))


def copy_verified(destination, catalog, staged):
    destination.mkdir(parents=True, exist_ok=True)
    seen = set()
    paths = set()
    totals = Counter()
    for album in catalog.values():
        folder = destination / album["title"]
        if folder.resolve().parent != destination.resolve():
            raise ValueError("Invalid category path")
        folder.mkdir(exist_ok=True)
        for key in album["items"]:
            ext = ".mp4" if key.startswith("v") else ".webp"
            name = key + ext
            path = folder / name
            raw = (staged / name).read_bytes()
            digest = hashlib.sha256(raw).digest()
            if digest in seen:
                raise ValueError("Duplicate content in gallery " + name)
            seen.add(digest)
            if not path.exists():
                with path.open("xb") as f:
                    f.write(raw)
            if path.is_symlink() or path.read_bytes() != raw:
                raise ValueError("Existing file differs. Choose an empty folder. " + name)
            paths.add(path)
            totals[ext] += 1
            totals["bytes"] += len(raw)
    actual = {file for file in destination.rglob("*") if file.is_file()}
    if paths!=actual:
        raise ValueError("Unexpected or missing files. Use a fresh export folder.")
    print(len(catalog), "categories verified", dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    export_folder(parser.parse_args().destination)
