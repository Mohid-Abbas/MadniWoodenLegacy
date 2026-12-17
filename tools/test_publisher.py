"""Functional tests with actual encoders and offline Drive responses."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch
from PIL import Image
import media_tools as m
import release as r
from tag_check import find_tag, already_tagged


def page(files, **extra):
    reply = MagicMock()
    reply.json.return_value = dict(files=files, **extra)
    return reply


def binary(raw):
    reply = MagicMock()
    reply.__enter__.return_value.iter_content.return_value = [raw[:10],raw[10:]]
    return reply


def folder(name):
    return dict(id=name,name=name,mimeType=r.FOLDER)


def photo(**kwargs):
    return dict(dict(id="x",name="sample.jpg",mimeType="image/jpeg",size=40),**kwargs)


class PublisherTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.dest = self.path/"media"
        self.catalog = m.load_catalog()

    def drive(self,*responses):
        session = MagicMock()
        session.get.side_effect = responses
        return r.import_drive(session,"parent",self.catalog,self.dest)

    def test_archive_and_retired_copies(self):
        known = r.fingerprints(self.catalog,self.dest)
        for key,(out,raw,canonical) in r.REVIEWED.items():
            if (canonical or key) in {k for a in self.catalog.values() for k in a["items"]}:
                self.assertTrue({raw,out} <= known)
        files = [photo(sha256Checksum=sha) for sha in sorted(known)]
        self.assertEqual(self.drive(page([folder("Doors")]),page(files)),(0,len(files),0))

    def test_missing_checksum_rename_across_albums_and_pagination(self):
        src = self.path/"sample.jpg"
        Image.new("RGB",(600,800),"white").save(src)
        raw = src.read_bytes()
        f = photo(size=len(raw))
        result = self.drive(page([folder("Kitchens")],nextPageToken="next"),page([folder("Doors")]),
                            page([f]),binary(raw),page([dict(f,name="other.jpg",id="y")]),binary(raw))
        self.assertEqual(result,(1,1,len(raw)*2))
        key = self.catalog["doors"]["items"][0]
        self.assertIn(key,self.catalog["doors"]["groups"]["More designs"])
        self.assertTrue(find_tag(m.source(self.dest/r.filename(key))))
        self.assertTrue((self.dest/(key+"-s.webp")).exists())

    def test_local_replacement_rebuilds_both_sizes(self):
        key = self.catalog["doors"]["cover"]
        gallery = {"doors":dict(title="Doors",cover=key,items=[key])}
        full = self.path/r.filename(key)
        Image.new("RGB",(680,400),"white").save(full)
        Image.new("RGB",(35,35),"red").save(self.path/(key+"-s.webp"))
        with patch.object(r,"load_catalog",return_value=gallery), patch.object(r,"MEDIA",self.path):
            r.build(self.path/"public")
        self.assertFalse(find_tag(m.source(full)))
        self.assertTrue(find_tag(m.source(self.path/"public/media"/full.name)))
        self.assertEqual(m.source(self.path/"public/media"/(key+"-s.webp")).width,430)

    def test_existing_tags_and_blank_corners(self):
        for color in ("white","black","grey"):
            self.assertFalse(find_tag(Image.new("RGB",(720,960),color)))
        for style in m.STYLES:
            with self.subTest(style=style):
                src = self.path/"other.jpg"
                im = Image.new("RGB",(720,960),"white")
                tag = m.label(im.size,position="Top left",style=style)
                im.paste(tag,mask=tag.getchannel("A"))
                im.save(src,quality=94)
                self.assertTrue(find_tag(m.source(src)))
                key = m.export(src,self.dest,auto_tag=True,compact=True)
                out = m.source(self.dest/r.filename(key))
                self.assertGreater(out.getpixel((660,900))[0],240)
                self.assertTrue(find_tag(out))

    def test_minimal_phone_layout(self):
        # Emulate the default Android proportions with the actual supplied art.
        from PIL import ImageDraw
        im = Image.new("RGB",(1080,1920),"grey")
        with Image.open(m.ROOT/"madni-logo.png") as logo:
            art = logo.crop((36,93,540,597)).resize((67,67))
            im.paste(art,(577,1821))
        draw = ImageDraw.Draw(im)
        draw.text((653,1819),m.BRAND,font=m.font("georgiab.ttf",30),fill="white",
                  stroke_width=3,stroke_fill="black")
        draw.text((653,1852),m.NAME+"  ·  "+m.PHONE,font=m.font("arialbd.ttf",26),
                  fill="white",stroke_width=3,stroke_fill="black")
        src = self.path/"phone.jpg"
        im.save(src,quality=90)
        self.assertTrue(find_tag(m.source(src)))

    def test_other_video_containers_and_audio(self):
        for ext,codec,sound in [("mov","libx264","aac"),("m4v","libx264","aac"),
                                ("webm","libvpx-vp9","libopus")]:
            with self.subTest(ext=ext):
                color = {"mov":"red", "m4v":"blue", "webm":"green"}[ext]
                src = self.path/("sample."+ext)
                m.run("-f","lavfi","-i",f"color={color}:s=640x360:d=1",
                      "-f","lavfi","-i","sine=duration=1","-c:v",codec,"-c:a",sound,src)
                data = src.read_bytes()
                f = dict(name=src.name,mimeType="video/"+ext,id="x",size=len(data))
                self.assertEqual(self.drive(page([folder("Kitchens")]),page([f]),binary(data))[0],1)
                clip = self.dest/r.filename(self.catalog["kitchen"]["items"][0])
                self.assertTrue(find_tag(m.source(clip,.92)))
                m.run("-i",clip,"-map","0:a:0","-f","null","-")
                self.assertLess(clip.read_bytes().find(b"moov"),clip.read_bytes().find(b"mdat"))

    def test_drive_silent_clip_and_copy(self):
        src = self.path/"raw.mp4"
        m.run("-f","lavfi","-i","color=white:s=320x560:d=1","-c:v","libx264",src)
        raw = src.read_bytes()
        f = dict(name="door.mp4",mimeType="video/mp4",id="x",size=len(raw),sha256Checksum=r.checksum(src))
        result = self.drive(page([folder("Doors")]),page([f,dict(f,id="y",name="copy.mp4")]),binary(raw))
        self.assertEqual(result,(1,1,len(raw)))
        key = self.catalog["doors"]["items"][0]
        clip = self.dest/r.filename(key)
        self.assertTrue(already_tagged(m.source(clip),clip))
        self.assertTrue((self.dest/(key+"-s.webp")).is_file())
        self.assertTrue(find_tag(m.source(clip,.92)))
        new = m.export(clip,self.path,auto_tag=True,compact=True)
        copy = m.source(self.path/r.filename(new),.92)
        self.assertTrue(find_tag(copy))
        self.assertGreater(copy.getpixel((260,520))[0],230)
        partial = self.path/"partial.mp4"
        m.run("-i",clip,"-vf","drawbox=color=white:t=fill:enable='gte(t,0.5)'","-c:v","libx264",partial)
        with self.assertRaisesRegex(ValueError,"tag changes"):
            already_tagged(m.source(partial),partial)

    def test_incomplete_listing_and_repeated_token(self):
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            self.drive(page([],incompleteSearch=True))
        with self.assertRaisesRegex(ValueError,"repeated"):
            self.drive(page([],nextPageToken="a"),page([],nextPageToken="a"))

    def test_invalid_folders(self):
        for entries in ([],[folder("unknown")],[folder("Doors"),folder("doors")],[photo()]):
            with self.subTest(entries=entries),self.assertRaises(ValueError):
                self.drive(page(entries))

    def test_bad_uploads(self):
        for file in (photo(id="../secret"),photo(mimeType="video/mp4"),photo(name="bad.exe"),
                     photo(size=0),photo(size=r.MAX_FILE+1),folder("Nested")):
            with self.subTest(file=file), self.assertRaises(ValueError):
                self.drive(page([folder("Doors")]),page([file]))
        with patch.object(r,"MAX_BATCH",20), self.assertRaisesRegex(ValueError,"budget"):
            self.drive(page([folder("Doors")]),page([photo()]))

    def test_damaged_downloads(self):
        for file,data in ((photo(),b'x'*39),(photo(),b'x'*41),(photo(),b'x'*40),
                          (photo(sha256Checksum='a'*64),b'x'*40),
                          (photo(name="bad.mov",mimeType="video/quicktime"),b'x'*40)):
            with self.subTest(file=file),self.assertRaises((ValueError,OSError)):
                self.drive(page([folder("Doors")]),page([file]),binary(data))
        self.assertFalse(list(self.dest.glob("*")))
