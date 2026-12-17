from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import check_pages as pages


class PagesTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in pages.STATIC | {"media/p123456789abcde.webp","media/p123456789abcde-s.webp"}:
            dest = self.root/name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(b"test")

    def test_free_limits(self):
        with patch.object(pages, "MAX_FILES", len(pages.STATIC)+2), patch.object(pages, "MAX_BYTES", 4):
            pages.check(self.root)
            (self.root/"media/v123456789abcde.mp4").write_bytes(b"test")
            with self.assertRaisesRegex(ValueError, "20,000"):
                pages.check(self.root)
        with patch.object(pages, "MAX_BYTES", 3), self.assertRaisesRegex(ValueError, "25 MiB"):
            pages.check(self.root)

    def test_prevent_unapproved_deployment(self):
        for filename in ("_worker.js","credentials.json","js/data.js","media/source.jpeg"):
            extra = self.root/filename
            extra.write_bytes(b"unapproved")
            with self.assertRaisesRegex(ValueError,"Unexpected file"):
                pages.check(self.root)
            extra.unlink()
        (self.root/"index.html").unlink()
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            pages.check(self.root)
