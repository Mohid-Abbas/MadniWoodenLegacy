from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image, ImageDraw

import media_tools as m
from label_cleanup import plan, ReviewRequired
from tag_check import find_tag, already_tagged


def old(y):
    im = Image.new("RGB",(960,720),"white")
    ImageDraw.Draw(im).text((25,y),"Old workshop    0300 1234567",font=m.font("arialbd.ttf",31),fill="black")
    return im


class CleanupTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_top_and_bottom_labels(self):
        for y in [8,668]:
            src = self.root/f"{y}.png"
            old(y).save(src)
            original = src.read_bytes()
            key = m.export(src,self.root,compact=True,auto_tag=True)
            out = m.source(self.root/(key+".webp"))
            self.assertLess(out.height,720)
            self.assertIsNotNone(find_tag(out))
            self.assertGreater(out.crop((0,0,505,out.height)).convert("L").getextrema()[0],235)
            self.assertEqual(src.read_bytes(),original)

    def test_wrong_number_in_matching_design(self):
        im = Image.new("RGB",(960,720),"white")
        label = m.label(im.size,phone="03000000000")
        im.paste(label,mask=label.getchannel("A"))
        self.assertFalse(find_tag(im))
        crop,keep = plan(im)
        self.assertFalse(keep)
        self.assertGreaterEqual(crop[3],17)

    def test_middle_label_needs_review(self):
        src = self.root/"middle.png"
        old(350).save(src)
        with self.assertRaises(ReviewRequired):
            m.export(src,self.root,auto_tag=True)
        self.assertEqual(list(self.root.glob("*.webp")),[])

    def test_video_with_late_label(self):
        for y in (668,340):
            with self.subTest(y=y):
                for n,frame in enumerate([Image.new("RGB",(960,720),"white"),old(y),old(y)]):
                    frame.save(self.root/f"image{n}.png")
                src = self.root/f"sample-{y}.mp4"
                m.run("-framerate","2","-i",self.root/"image%d.png","-vf","fps=12",
                      "-c:v","libx264","-pix_fmt","yuv420p",src)
                if y==340:
                    with self.assertRaises(ReviewRequired):
                        m.export(src,self.root,compact=True,position="Top right",auto_tag=True)
                    continue
                key = m.export(src,self.root,compact=True,position="Top right",auto_tag=True)
                clip = self.root/(key+".mp4")
                first = m.source(clip)
                self.assertTrue(already_tagged(first,clip))
                end = m.source(clip,1.25)
                self.assertLess(end.height,540)
                self.assertGreater(end.crop((0,150,end.width,end.height)).convert("L").getextrema()[0],220)
