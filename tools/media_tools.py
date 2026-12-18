"""Offline portfolio exporter. Always render from the source file."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "js/catalog.js"
MEDIA = ROOT / "media"
NAME, PHONE = "Muhammad Abbas", "03004339143"
BRAND = "Madni Wooden Legacy"
STYLES = ("Walnut", "Gold monogram", "Ivory", "Signature", "Forest green", "Slim bar")
VIDEOS = {".mp4", ".mov", ".m4v", ".webm"}
PHOTOS = {".jpg", ".jpeg", ".png", ".webp"}
Image.MAX_IMAGE_PIXELS = 40000000


def ffmpeg():
    local = Path(__file__).parent/"runtime"/"ffmpeg.exe"
    if local.is_file():
        return str(local)
    if path := shutil.which("ffmpeg"):
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    p = subprocess.run([ffmpeg(), "-nostdin", "-hide_banner", "-loglevel", "error", *args],
                       capture_output=True, timeout=900, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace")[-280:] or "Video conversion failed")
    return p.stdout


def video_input(path):
    # Limit the demuxer and protocols. Do not accept playlists masquerading as videos.
    fmt = "matroska" if path.suffix.lower() == ".webm" else "mov"
    return ["-protocol_whitelist", "file,pipe", "-f", fmt, "-i", path]


def source(path, seconds=0):
    if path.stat().st_size > 500_000_000:
        raise ValueError("The file exceeds 500 MB.")
    if path.suffix.lower() in VIDEOS:
        data = run("-ss", str(seconds), *video_input(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-")
        if not data:
            raise ValueError("No video frame at this time")
        return Image.open(io.BytesIO(data)).convert("RGB")
    with Image.open(path, formats=("JPEG", "PNG", "WEBP")) as original:
        if getattr(original, "is_animated", False):
            raise ValueError("Choose a still photo or a video")
        im = ImageOps.exif_transpose(original).convert("RGBA")
        bg = Image.new("RGB", im.size, "#faf8f2")
        bg.paste(im, mask=im.getchannel("A"))
        return bg


def font(name, size):
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default(size=size)


def styled_label(size, name, phone, position, style):
    """Render a corner badge on a transparent layer using a common design grid."""
    w,h = size
    unit = min(w*.034, h*.032)
    gold = "#efc27f"
    rects = {
        "Gold monogram": (1590,425),
        "Ivory": (1330,462),
        "Signature": (1390,470),
        "Forest green": (1300,464),
        "Slim bar": (1560,300),
    }
    if style not in rects:
        raise ValueError("Unknown tag style")
    width,height = rects[style]
    badge = Image.new("RGBA",(width,height))
    d = ImageDraw.Draw(badge)

    def line(text,y,typeface,points,color="white",x=None,stroke=0):
        face = font(typeface,points)
        align = "mm" if x is None else "lm"
        x = width//2 if x is None else x
        available = width-90 if align=="mm" else width-x-50
        if face.getlength(text) > available:
            face = font(typeface,int(points*available/face.getlength(text)))
        d.text((x,y),text,fill=color,font=face,anchor=align,
               stroke_width=stroke,stroke_fill=(24,16,10,215))

    box = (0,0,width-1,height-1)
    if style=="Gold monogram":
        d.rounded_rectangle(box,35,fill=(31,21,15,230))
        # The nested M follows the site's door-shaped mark.
        for path in [[(60,340),(60,150),(185,75),(310,150),(310,340)],
                     [(103,340),(103,197),(185,252),(267,197),(267,340)],
                     [(145,340),(145,276),(185,303),(225,276),(225,340)],
                     [(102,125),(185,182),(268,125)]]:
            d.line(path,fill=gold,width=17,joint="curve")
        d.line((370,65,370,360),fill=gold,width=6)
        line(BRAND,88,"georgiab.ttf",97,gold,x=425)
        line(name,215,"arial.ttf",96,x=425)
        line(phone,337,"arialbd.ttf",106,x=425)
    elif style=="Ivory":
        d.rounded_rectangle(box,50,fill=(255,248,229,244),outline="#976731",width=10)
        line(BRAND,96,"georgiab.ttf",101,"#402718")
        d.line((185,186,1145,186),fill="#b17c40",width=6)
        d.polygon([(630,186),(665,159),(700,186),(665,213)],fill="#9b6027")
        line(name,265,"georgiai.ttf",100,"#352416")
        line(phone,382,"arialbd.ttf",107,"#78451c")
    elif style=="Signature":
        line(BRAND.upper(),83,"arialbd.ttf",89,stroke=12)
        line(name,223,"segoescb.ttf",129,stroke=12)
        line(phone,390,"arialbd.ttf",104,stroke=12)
    elif style=="Forest green":
        d.rounded_rectangle(box,42,fill=(13,55,45,241))
        line(BRAND,94,"georgiab.ttf",98)
        line(name,215,"arial.ttf",97,"#fff4df")
        d.rounded_rectangle((171,293,1129,433),70,fill=gold)
        line(phone,361,"arialbd.ttf",109,"#112e23")
    elif style=="Slim bar":
        d.rounded_rectangle(box,35,fill=(15,18,18,215))
        line(BRAND,79,"georgiab.ttf",112)
        line(name+"  |  "+phone,213,"arialbd.ttf",98,"#ffe3b3")
    scale = min(unit/100, w*.63/width, h*.26/height)
    badge = badge.resize((round(width*scale),round(height*scale)),Image.Resampling.LANCZOS)
    pad = max(4,round(min(w,h)*.027))
    x = pad if "left" in position else w-badge.width-pad
    y = pad if "Top" in position else h-badge.height-pad
    layer = Image.new("RGBA",size)
    layer.paste(badge,(x,y))
    return layer


def label(size, name=NAME, phone=PHONE, position="Bottom right", style=STYLES[0]):
    if style != STYLES[0]:
        return styled_label(size,name,phone,position,style)
    w, h = size
    layer = Image.new("RGBA", size)
    d = ImageDraw.Draw(layer)
    unit = max(11, round(min(w * .034, h * .032)))
    while True:
        title = font("georgiab.ttf", unit)
        brand = BRAND
        number = font("arial.ttf", unit)
        width = int(max(title.getlength(brand), number.getlength(name), number.getlength(phone)) + unit * 1.45)
        if width < w * .69 or unit <= 8:
            break
        unit -= 1
    height = round(4.34 * unit)
    pad = max(4, round(min(w,h) * .027))
    x = pad if "left" in position else w - width - pad
    y = pad if "Top" in position else h - height - pad
    d.rounded_rectangle((x,y,x+width,y+height), radius=unit//4, fill=(27,22,15,215))
    d.rectangle((x,y+unit*.45,x+max(1,unit*.115),y+height-unit*.45), fill="#e9bf82")
    d.text((x+unit*.72,y+unit*.94), brand, anchor="lm", font=title, fill="white")
    d.text((x+unit*.72,y+unit*2.24), name, anchor="lm", font=number, fill="white")
    d.text((x+unit*.72,y+unit*3.42), phone, anchor="lm", font=number, fill="#ffe1ab")
    return layer


def prepare(im, video, crop, name, phone, position, compact=False, style=STYLES[0], keep_tag=False):
    if len(crop) != 4 or not all(0 <= n <= 45 for n in crop):
        raise ValueError("Use crop percentages from 0 to 45.")
    w,h = im.size
    l,t,r,b = [round(s*n/100) for s,n in zip((w,h,w,h),crop)]
    cw,ch = w-l-r,h-t-b
    if min(cw,ch)<120:
        raise ValueError("Crop too small. Keep at least 120 pixels on each side.")
    im = im.crop((l,t,w-r,h-b))
    limit = (720 if compact else 1280) if video else (960 if compact else 1920)
    im.thumbnail((limit,limit),Image.Resampling.LANCZOS)
    if video:
        im = im.resize((im.width//2*2,im.height//2*2))
    tag = None if keep_tag else label(im.size, name, phone, position, style)
    if tag is not None:
        im.paste(tag, mask=tag.getchannel("A"))
    return im, tag, f"crop={cw}:{ch}:{l}:{t}:exact=1,scale={im.width}:{im.height},setsar=1"


def export(path, folder, crop=(0,0,0,0), name=NAME, phone=PHONE, position="Bottom right", compact=False, refresh=False, style=STYLES[0], auto_tag=False):
    ext = path.suffix.lower()
    video = ext in VIDEOS
    if ext not in VIDEOS | PHOTOS or path.stat().st_size > 500_000_000:
        raise ValueError("Use JPG, PNG, WebP, MOV, MP4, M4V or WebM under 500 MB.")
    original = None
    keep = False
    if auto_tag and not any(crop):
        from label_cleanup import plan
        original = source(path)
        crop,keep = plan(original,path if video else None)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256")
    digest.update(json.dumps([crop,name,phone,position,compact]).encode())
    # Preserve the original design IDs and give each alternative its own export.
    if style != STYLES[0]:
        digest.update(style.encode())
    key = ("v" if video else "p") + digest.hexdigest()[:14]
    folder.mkdir(exist_ok=True, parents=True)
    target = folder / (key + (".mp4" if video else ".webp"))
    preview = folder / (key + "-s.webp")
    if not refresh and target.exists() and preview.exists():
        return key
    if original is None:
        original = source(path)
    im,tag,filters = prepare(original,video,crop,name,phone,position,compact,style,keep)
    del original
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        temp = Path(tmp)/target.name
        if video:
            opts = ["-crf","27","-maxrate","430k","-bufsize","860k"] if compact else ["-crf","22"]
            inputs = video_input(path)
            graph = f"[0:v:0]{filters},format=yuv420p[out]"
            if tag is not None:
                overlay = Path(tmp)/"tag.png"
                tag.save(overlay)
                inputs.extend(["-i",overlay])
                # Repeat the single transparent tag frame until the main video ends.
                graph = (f"[0:v:0]{filters}[base];"
                         "[base][1:v]overlay=0:0:eof_action=repeat:repeatlast=1:shortest=0,format=yuv420p[out]")
            run("-xerror",*inputs,"-filter_complex",graph,
                "-map","[out]","-map","0:a:0?","-map_metadata","-1","-map_chapters","-1",
                "-c:v","libx264","-preset","veryfast","-threads","3",*opts,
                "-c:a","aac","-b:a","64k","-movflags","+faststart",temp)
        else:
            im.save(temp, quality=76 if compact else 89, exif=b"", icc_profile=None)
        im.thumbnail((430,430), Image.Resampling.LANCZOS)
        thumb = Path(tmp)/preview.name
        im.save(thumb,quality=70,exif=b"",icc_profile=None)
        temp.replace(target)
        thumb.replace(preview)
    return key


def load_catalog():
    return json.loads(CATALOG.read_text(encoding="utf8").removeprefix("const catalog = ").strip().removesuffix(";"))


def save_catalog(data, path=CATALOG):
    tmp = path.with_suffix(".part")
    tmp.write_text("const catalog = " + json.dumps(data,separators=(",",":")) + ";\n", encoding="utf8")
    tmp.replace(path)
    if path.name == "catalog.js":
        summary = {}
        for key,album in data.items():
            summary[key] = {field:album[field] for field in ("title","cover","group") if field in album}
            summary[key]["count"] = len(album["items"])
            summary[key]["clips"] = sum(k.startswith("v") for k in album["items"])
        short = path.with_name("collections.js")
        temp = short.with_suffix(".part")
        temp.write_text("const catalog = " + json.dumps(summary,separators=(",",":")) + ";\n",encoding="utf8")
        temp.replace(short)


def add_item(catalog, category, key):
    if any(key in album["items"] for album in catalog.values()):
        return False
    album = catalog[category]
    album["items"].insert(0, key)
    if "groups" in album:
        album["groups"]["More designs"].insert(0, key)
    return True


def process(path, category, crop, position, folder=None, style=STYLES[0]):
    video = path.suffix.lower() in VIDEOS
    if position == "Automatic":
        position = "Top right" if video else "Bottom right"
    if path.resolve().is_relative_to(MEDIA.resolve()):
        raise ValueError("This is an exported file. Choose the original to prevent double tags.")
    if folder:
        # The sharing folder gets one file. Do not mix in gallery thumbnails.
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp)
            key = export(path, work, crop=crop, position=position, style=style)
            ext = ".mp4" if video else ".jpg"
            target = folder / ("Madni-" + key + ext)
            if target.exists():
                return None
            if not video:
                with Image.open(work/(key+".webp")) as im:
                    im.save(work/(key+ext),quality=94,optimize=True)
            (work/(key+ext)).rename(target)
            return target
    key = export(path, MEDIA, crop=crop, position=position, compact=True, style=style)
    catalog = load_catalog()
    if not add_item(catalog, category, key):
        return None
    save_catalog(catalog)
    return key
