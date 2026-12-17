"""Run with python -m unittest discover -s tools"""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from PIL import Image, ImageChops, ImageStat
import media_tools as media
import release


class PortfolioTests(unittest.TestCase):
    def test_catalog_and_previews(self):
        catalog = media.load_catalog()
        ids = release.validate(catalog,media.MEDIA)
        for name in ("index.html","about.html","js/main.js"):
            import re
            static = re.findall(r"\bp[0-9a-f]{14}\b",(media.ROOT/name).read_text(encoding="utf8"))
            self.assertTrue(set(static) <= ids)
        for path in media.MEDIA.glob("*.webp"):
            with Image.open(path) as im:
                im.load()
                self.assertFalse(im.getexif(),path)

    def test_repeated_import_and_corrupt_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"sample.jpg"
            Image.new("RGB",(720,360),"white").save(src)
            raw = src.read_bytes()
            key = media.export(src,root)
            self.assertEqual(key,media.export(src,root))
            self.assertEqual(raw,src.read_bytes())
            im = media.source(root/(key+".webp"))
            self.assertLess(im.getpixel((660,330))[0],130)
            self.assertGreater(im.getpixel((15,15))[0],240)
            src.write_bytes(b"invalid")
            with self.assertRaises(OSError):
                media.export(src,root)

    def test_drive_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"sample.png"
            Image.new("RGB",(420,600),"grey").save(src)
            raw = src.read_bytes()
            listing = Mock()
            listing.json.return_value = {"files":[{"mimeType":release.FOLDER,"id":"abc","name":"Doors"}]}
            file = {"mimeType":"image/png","id":"file","name":"../sample.png","size":len(raw),
                    "sha256Checksum":hashlib.sha256(raw).hexdigest()}
            files = Mock()
            files.json.return_value = {"files":[file]}
            data = Mock()
            data.__enter__ = Mock(return_value=data)
            data.__exit__ = Mock(return_value=False)
            data.iter_content.return_value = [raw]
            session = Mock()
            session.get.side_effect = [listing,files,data]*3
            catalog = media.load_catalog()
            start = len(catalog["doors"]["items"])
            for _ in range(2):
                release.import_drive(session,"root",catalog,root/"export")
            self.assertEqual(len(catalog["doors"]["items"]),start+1)
            self.assertEqual(src.read_bytes(),raw)
            file["sha256Checksum"] = "incorrect"
            with self.assertRaises(ValueError):
                release.import_drive(session,"root",catalog,root/"export")

    def test_video_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"sample.mp4"
            media.run("-f","lavfi","-i","color=white:s=320x560:d=1",
                      "-f","lavfi","-i","sine=duration=1","-c:v","libx264","-c:a","aac",src)
            keys = set()
            for style in media.STYLES:
                with self.subTest(style=style):
                    key = media.export(src,root,position="Top right",compact=True,
                                       crop=(10,0,10,0),style=style)
                    self.assertNotIn(key,keys)
                    keys.add(key)
                    out = root/(key+".mp4")
                    expected = Image.new("RGB",(256,560),"white")
                    tag = media.label(expected.size,position="Top right",style=style)
                    expected.paste(tag,mask=tag.getchannel("A"))
                    area = tag.getbbox()
                    ref = expected.convert("L").crop(area)
                    frames = media.run("-i",out,"-map","0:v","-fps_mode","passthrough",
                                       "-pix_fmt","gray","-f","rawvideo","-")
                    length = expected.width*expected.height
                    self.assertEqual(len(frames),25*length)
                    for offset in range(0,len(frames),length):
                        frame = Image.frombytes("L",expected.size,frames[offset:offset+length])
                        error = ImageChops.difference(ref,frame.crop(area))
                        self.assertLess(ImageStat.Stat(error).mean[0],18)
                    media.run("-i",out,"-map","0:a:0","-f","null","-")


if __name__ == "__main__":
    unittest.main()
