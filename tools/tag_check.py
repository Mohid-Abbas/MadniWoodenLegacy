"""Recognize current corner artwork. This is intentionally not general OCR."""
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageChops, ImageDraw, ImageStat
from media_tools import label, STYLES, ROOT, video_input, run


def matches(sample, expected, mask, contrast=85, highlight=165):
    observed = sample.convert("L")
    light = ImageChops.multiply(mask, expected.point(lambda x: 255 if x > highlight else 0))
    dark = ImageChops.multiply(mask, expected.point(lambda x: 255 if x < 78 else 0))
    if not light.getbbox() or not dark.getbbox():
        return False
    delta = ImageStat.Stat(observed, light).mean[0] - ImageStat.Stat(observed, dark).mean[0]
    return delta > contrast and ImageStat.Stat(ImageChops.difference(observed, expected), mask).mean[0] < 48


def locate_tag(im):
    w,h = im.size
    if min(w,h) < 120:
        return None
    # Each desktop style uses the same dimensions and margins in all four corners.
    if max(w,h) <= 1920:
        for style in STYLES:
            layer = label(im.size,position="Top left",style=style)
            left,top,right,bottom = layer.getbbox()
            badge = layer.crop((left,top,right,bottom))
            del layer
            mask = badge.getchannel("A").point(lambda a: 255 if a >= 180 else 0)
            expected = badge.convert("L")
            dx = dy = int(style == "Walnut")
            if style == "Signature":
                other = label(im.size,position="Bottom right",style=style).getbbox()
                dx,dy = other[0]-(w-right),other[1]-(h-bottom)
            for x in (w-right+dx,left):
                for y in (h-bottom+dy,top):
                    box = (x,y,x+badge.width,y+badge.height)
                    sample = im.crop(box)
                    if matches(sample,expected,mask):
                        # A similar plaque with different lettering must be replaced.
                        error = ImageChops.difference(sample.convert("L"),expected)
                        bad = ImageChops.multiply(error.point(lambda n: 255 if n>85 else 0),mask)
                        # Inspect small sections so changing even a few digits matters.
                        step = max(12, badge.height//3)
                        valid = all(ImageStat.Stat(bad.crop((i,j,i+step,j+step))).mean[0]<12
                                    for i in range(0,badge.width,step)
                                    for j in range(0,badge.height,step))
                        return box,valid

    # Madni Studio's Minimal logo and text, using the Android canvas coordinates.
    with Image.open(ROOT/"madni-logo.png") as art:
        logo = art.crop((36,93,540,597)).convert("L").resize((40,40))
    mask = Image.new("L",(40,40))
    ImageDraw.Draw(mask).ellipse((1,1,38,38),fill=255)
    pad = min(w,h)*.027
    for factor in (.9,1,.8,1.1,.7,1.2,1.3,1.4,1.5):
        scale = min(w*.49/1850,h*.095/282)*factor
        if scale*262 < 23:
            continue
        for x in (w-pad-1850*scale,pad):
            for y in (h-pad-282*scale,pad):
                area = tuple(round(n) for n in (x+10*scale,y+10*scale,x+272*scale,y+272*scale))
                sample = im.crop(area).resize((40,40))
                if matches(sample,logo,mask,contrast=60,highlight=115):
                    lines = im.crop((round(x+308*scale),round(y),round(x+1600*scale),round(y+282*scale)))
                    if all(ImageStat.Stat(half.convert("L")).stddev[0] > 35 for half in
                           (lines.crop((0,0,lines.width,lines.height//2)),
                            lines.crop((0,lines.height//2,lines.width,lines.height)))):
                        return tuple(round(n) for n in (x,y,x+1850*scale,y+282*scale)),True
    return None


def find_tag(im):
    found = locate_tag(im)
    return found[0] if found and found[1] else None


def already_tagged(im, video=None):
    box = find_tag(im)
    if not box:
        return False
    if video is None:
        return True
    # A first-frame match alone cannot establish that the tag lasts the whole clip.
    x,y,r,b = box
    frame_size = 96*32
    limit = frame_size*60000
    with TemporaryDirectory() as tmp:
        raw = Path(tmp)/"corner.gray"
        run("-xerror",*video_input(video),"-map","0:v:0","-vf",
            f"crop={r-x}:{b-y}:{x}:{y}:exact=1,scale=96:32",
            "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-fs",str(limit),raw)
        if not 0 < raw.stat().st_size < limit or raw.stat().st_size % frame_size:
            raise ValueError("Cannot verify the existing tag throughout this clip. Use the original.")
        with raw.open("rb") as src:
            ref = Image.frombytes("L",(96,32),src.read(frame_size))
            while frame := src.read(frame_size):
                diff = ImageChops.difference(ref,Image.frombytes("L",(96,32),frame))
                if ImageStat.Stat(diff).mean[0] > 35:
                    raise ValueError("The existing video tag changes. Upload a clean original.")
    return True
