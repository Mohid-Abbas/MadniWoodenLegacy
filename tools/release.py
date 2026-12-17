"""Prepare a public-only static site in a fresh directory. Optional Drive overlay."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from media_tools import ROOT, MEDIA, VIDEOS, PHOTOS, export, add_item, load_catalog, save_catalog

PAGES = ("index.html","about.html","contact.html","collections.html","project.html",
         "style.css","madni-logo.png","js/main.js")
FOLDER = "application/vnd.google-apps.folder"
API = "https://www.googleapis.com/drive/v3/files"
MAX_FILE = 100_000_000
MAX_BATCH = 750_000_000


def children(session, parent):
    if not re.fullmatch(r"[A-Za-z0-9_-]+",parent):
        raise ValueError("Invalid folder ID")
    params = {"q":f"'{parent}' in parents and trashed = false",
              "fields":"nextPageToken,incompleteSearch,files(id,mimeType,name,size,sha256Checksum)",
              "pageSize":500,"orderBy":"createdTime"}
    while True:
        response = session.get(API,params=params,timeout=40)
        response.raise_for_status()
        data = response.json()
        if data.get("incompleteSearch"):
            raise ValueError("Incomplete folder listing")
        yield from data["files"]
        if not data.get("nextPageToken"):
            break
        params["pageToken"] = data["nextPageToken"]


def import_drive(session, parent, catalog, dest):
    import hashlib
    by_title = {c["title"].casefold():key for key,c in catalog.items()}
    total = count = 0
    for sub in children(session,parent):
        if sub["mimeType"] != FOLDER:
            continue
        category = by_title.get(sub["name"].strip().casefold())
        if not category:
            raise ValueError("Unrecognized upload folder. Use an exact collection title.")
        for item in children(session,sub["id"]):
            ext = Path(item["name"]).suffix.lower()
            if ext not in PHOTOS | VIDEOS or not item["mimeType"].startswith(("image/","video/")):
                raise ValueError("Only supported videos and photos belong in an upload collection.")
            size = int(item["size"])
            total += size
            if not 0 < size <= MAX_FILE or total > MAX_BATCH:
                raise ValueError("Upload size limit exceeded")
            if not re.fullmatch(r"[A-Za-z0-9_-]+",item["id"]):
                raise ValueError("Invalid file ID")
            with TemporaryDirectory() as tmp:
                # Never use the submitted filename for filesystem operations.
                path = Path(tmp)/("input"+ext)
                sha = hashlib.sha256()
                with session.get(API+"/"+item["id"],params={"alt":"media"},stream=True,timeout=90) as response:
                    response.raise_for_status()
                    with path.open("wb") as out:
                        for chunk in response.iter_content(256*1024):
                            if out.tell()+len(chunk)>size:
                                raise ValueError("Unexpected file size")
                            out.write(chunk)
                            sha.update(chunk)
                if path.stat().st_size != size or sha.hexdigest() != item.get("sha256Checksum",sha.hexdigest()):
                    raise ValueError("Download was incomplete or changed during import")
                key = export(path,dest,compact=True,position="Top right" if ext in VIDEOS else "Bottom right")
                count += int(add_item(catalog,category,key))
    print(f"Added {count} designs from approved Drive folders")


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


def build(dest, drive=False):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Choose a new or empty export directory")
    catalog = load_catalog()
    items = validate(catalog,MEDIA)
    folder = dest/"media"
    folder.mkdir(parents=True,exist_ok=True)
    (dest/"js").mkdir()
    for file in PAGES:
        shutil.copyfile(ROOT/file,dest/file)
    for item in items:
        for ext in ["-s.webp",".mp4" if item.startswith("v") else ".webp"]:
            shutil.copyfile(MEDIA/(item+ext),folder/(item+ext))
    if drive:
        with drive_session() as session:
            import_drive(session,os.environ["DRIVE_UPLOAD_FOLDER"],catalog,folder)
    print(f"Verified {len(validate(catalog,folder))} gallery items")
    save_catalog(catalog,dest/"js/catalog.js")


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
