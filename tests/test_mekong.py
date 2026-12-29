import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class MekongTest(unittest.TestCase):
    def test_reproduce_and_reject_changes(self):
        version = "mekong-1.0.0"
        published = SITE / "releases"
        src = published / version
        header = json.loads((src / "mekong.json").read_bytes())
        self.assertEqual(header["cm"], [0, 20, 50, 100, 200, 500])
        self.assertIn("CC BY-NC-SA 4.0", header["credit"])
        self.assertIn("do not incur any liability", header["water"])
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp)
            root = stage / "releases"
            grid = stage / "classes.png"
            shutil.copy(published / "objects" / (header["sha256"] + ".png"), grid)
            image, = release(root, version, stage)
            self.assertEqual(release(root, version), {image})
            for name in ("manifest.json", "mekong.json"):
                self.assertEqual((root / version / name).read_bytes(), (src / name).read_bytes())
            with self.assertRaises(FileExistsError):
                release(root, version, stage)
            image.write_bytes(grid.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "connectivity grid"):
                release(root, version)
            with self.assertRaisesRegex(ValueError, "Unknown Mekong"):
                release(root, "mekong-1.0.1", stage)
