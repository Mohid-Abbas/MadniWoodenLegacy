"""Prepare a public-only static site in a fresh directory. Optional Drive overlay."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from media_tools import ROOT, MEDIA, VIDEOS, PHOTOS, export, add_item, load_catalog, save_catalog
from label_cleanup import ReviewRequired

PAGES = ("index.html","about.html","contact.html","collections.html","project.html",
         "style.css","brand.webp","js/main.js")
FOLDER = "application/vnd.google-apps.folder"
API = "https://www.googleapis.com/drive/v3/files"
VERSION = "1.3"
REVIEWED = json.loads(Path(__file__).with_name("reviewed-media.json").read_text(encoding="utf-8-sig"))
MAX_FILE = 100_000_000
MAX_BATCH = 750_000_000


def children(session, parent):
    if not re.fullmatch(r"[A-Za-z0-9_-]+",parent):
        raise ValueError("Invalid folder ID")
    params = {"q":f"'{parent}' in parents and trashed = false",
              "fields":"nextPageToken,incompleteSearch,files(id,mimeType,name,size,sha256Checksum)",
              "pageSize":500,"orderBy":"createdTime"}
    pages = set()
    while True:
        response = session.get(API,params=params,timeout=40)
        response.raise_for_status()
        data = response.json()
        if data.get("incompleteSearch"):
            raise ValueError("Incomplete folder listing")
        yield from data["files"]
        if not data.get("nextPageToken"):
            break
        token = data["nextPageToken"]
        if token in pages:
            raise ValueError("Drive repeated a page. Retry before publishing.")
        pages.add(token)
        params["pageToken"] = token


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def filename(key):
    return key+(".mp4" if key.startswith("v") else ".webp")


def fingerprints(catalog, dest):
    keys = {k for album in catalog.values() for k in album["items"]}
    seen = set()
    for key,(tagged,original,canonical) in REVIEWED.items():
        if (canonical or key) in keys:
            seen.update((tagged,original))
    for key in keys - REVIEWED.keys():
        path = dest/filename(key)
        if path.exists():
            seen.add(checksum(path))
    return seen


def download(session, item, path, size):
    sha = hashlib.sha256()
    with session.get(API+"/"+item["id"],params={"alt":"media"},stream=True,timeout=90) as response:
        response.raise_for_status()
        with path.open("wb") as out:
            for chunk in response.iter_content(256*1024):
                if out.tell()+len(chunk)>size:
                    raise ValueError("Unexpected file size")
                out.write(chunk)
                sha.update(chunk)
    digest = sha.hexdigest()
    if path.stat().st_size != size or digest != item.get("sha256Checksum",digest):
        raise ValueError("Download was incomplete or changed during import")
    return digest


def import_drive(session, parent, catalog, dest):
    by_title = {c["title"].casefold():key for key,c in catalog.items()}
    seen = fingerprints(catalog,dest)
    total = count = skipped = held = 0
    categories = {}
    for sub in children(session,parent):
        if sub["mimeType"] != FOLDER:
            raise ValueError("Move loose uploads into their collection folders.")
        category = by_title.get(sub["name"].strip().casefold())
        if not category or category in categories:
            raise ValueError("Use one folder per collection with its exact title.")
        categories[category] = sub["id"]
    if not categories:
        raise ValueError("No collection folders found. Check the approved folder and access.")
    for category in sorted(categories):
        for item in children(session,categories[category]):
            ext = Path(item["name"]).suffix.lower()
            if (ext not in PHOTOS | VIDEOS or
                not item["mimeType"].startswith("video/" if ext in VIDEOS else "image/")):
                raise ValueError("Only supported videos and photos belong in an upload collection.")
            if not re.fullmatch(r"[A-Za-z0-9_-]+",item["id"]):
                raise ValueError("Invalid file ID")
            size = int(item["size"])
            if not 0 < size <= MAX_FILE:
                raise ValueError("Upload size limit exceeded")
            if item.get("sha256Checksum") in seen:
                skipped += 1
                continue
            total += size
            if total > MAX_BATCH:
                raise ValueError("Drive download budget exceeded")
            with TemporaryDirectory() as tmp:
                path = Path(tmp)/("input"+ext)
                digest = download(session,item,path,size)
                if digest in seen:
                    skipped += 1
                    continue
                work = Path(tmp)/"converted"
                try:
                    key = export(path,work,compact=True,auto_tag=True,
                                 position="Top right" if ext in VIDEOS else "Bottom right")
                except ReviewRequired as error:
                    held += 1
                    print(f"Review needed in {category} ({digest[:12]}): {error}")
                    continue
                output = checksum(work/filename(key))
                seen.add(digest)
                if output in seen or not add_item(catalog,category,key):
                    skipped += 1
                    continue
                dest.mkdir(parents=True,exist_ok=True)
                for name in (filename(key),key+"-s.webp"):
                    shutil.copyfile(work/name,dest/name)
                seen.add(output)
                count += 1
    print(f"Drive added {count}, held {held} for review, skipped {skipped} duplicates, downloaded {total} bytes")
    return count,skipped,total


def drive_session():
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ.pop("DRIVE_READER_JSON"))
    info["token_uri"] = "https://oauth2.googleapis.com/token"
    credentials = Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/drive.readonly"])
    return AuthorizedSession(credentials)


def validate(catalog, media):
    seen = set()
    for key, album in catalog.items():
        items = album["items"]
        if not re.fullmatch("[a-z0-9-]+", key) or album["cover"] not in items:
            raise ValueError("Invalid collection or cover")
        for group in album.get("groups",{}).values():
            if not set(group).issubset(items):
                raise ValueError("Missing group item")
        for item in items:
            if item in seen or not re.fullmatch("[pv][0-9a-f]{14}",item):
                raise ValueError("Repeated or invalid media ID")
            seen.add(item)
            for suffix in ["-s.webp",".mp4" if item.startswith("v") else ".webp"]:
                if (media/(item+suffix)).stat().st_size == 0:
                    raise ValueError("Empty media")
    return seen


def stage_media(items, folder):
    folder.mkdir(parents=True,exist_ok=True)
    for item in items:
        full = MEDIA/filename(item)
        preview = item+"-s.webp"
        if item in REVIEWED and checksum(full) == REVIEWED[item][0]:
            shutil.copyfile(full,folder/full.name)
            shutil.copyfile(MEDIA/preview,folder/preview)
        else:
            # Regenerate both sizes from an unrecognized local replacement in isolation.
            with TemporaryDirectory() as tmp:
                work = Path(tmp)
                key = export(full,work,compact=True,auto_tag=True,
                             position="Top right" if item.startswith("v") else "Bottom right")
                shutil.copyfile(work/filename(key),folder/full.name)
                shutil.copyfile(work/(key+"-s.webp"),folder/preview)


def build(dest, drive=False):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Choose a new or empty export directory")
    catalog = load_catalog()
    items = validate(catalog,MEDIA)
    folder = dest/"media"
    print(f"Madni gallery publisher {VERSION}")
    stage_media(items,folder)
    (dest/"js").mkdir()
    for file in PAGES:
        shutil.copyfile(ROOT/file,dest/file)
    if drive:
        with drive_session() as session:
            import_drive(session,os.environ["DRIVE_UPLOAD_FOLDER"],catalog,folder)
    print(f"Verified {len(validate(catalog,folder))} gallery items")
    save_catalog(catalog,dest/"js/catalog.js")
    # Only final, validated public copies may enter the YouTube queue.
    videos = [{"id":key, "title":album["title"], "sha256":checksum(folder/filename(key))}
              for album in catalog.values() for key in album["items"] if key.startswith("v")]
    (dest/"videos.json").write_text(json.dumps(videos,separators=(",",":")),encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--drive",action="store_true")
    args = parser.parse_args()
    if args.output.suffix.lower()==".zip":
        from zipfile import ZipFile
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)/"site"
            build(dest,args.drive)
            archive = args.output.with_suffix(".zip.part")
            with ZipFile(archive,"w") as z:
                for f in sorted(dest.rglob("*")):
                    if f.is_file():
                        z.write(f,f.relative_to(dest))
            with ZipFile(archive) as z:
                if z.testzip() is not None:
                    raise ValueError("ZIP verification failed")
            archive.replace(args.output)
            print(f"Ready: {args.output.resolve()}")
    else:
        build(args.output,args.drive)
