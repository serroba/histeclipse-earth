import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release, validate_relief


class ReliefTest(unittest.TestCase):
    def test_rebuild_sparse_level_and_keep_old_pin(self):
        published = SITE / "releases"
        version = "relief-1.0.0"
        initial = published / version
        rows = json.loads((initial / "relief-4.json").read_bytes())["tiles"]
        self.assertEqual(len(rows), 426)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            out = Path(tmp) / "releases"
            for x, y, size, sha in rows:
                image = published / "objects" / f"{sha}.webp"
                self.assertEqual(image.stat().st_size, size)
                tile = source / f"4/{x}/{y}.webp"
                tile.parent.mkdir(parents=True, exist_ok=True)
                tile.write_bytes(image.read_bytes())
            grid = source / "manifest.json"
            grid.write_bytes((initial / "relief-grid.json").read_bytes())
            objects = release(out, version, source)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            grid.write_bytes(grid.read_bytes() + b"\n")
            self.assertEqual(release(out, "relief-1.0.1", source), objects)
            self.assertEqual(release(out, version), objects)
            tile.unlink()
            with self.assertRaisesRegex(ValueError, "Missing or extra"):
                release(out, "relief-1.0.2", source)
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt relief"):
                release(out, version)

    def test_reject_lossy_or_wrong_size(self):
        # One of the terrain's own: the other WebPs here are of other sizes and kinds.
        rows = json.loads((SITE / "releases/relief-1.0.0/relief-4.json").read_bytes())["tiles"]
        raw = bytearray((SITE / "releases/objects" / f"{rows[0][3]}.webp").read_bytes())
        raw[21] ^= 1
        with self.assertRaisesRegex(ValueError, "dimensions"):
            validate_relief(raw)
        raw[15] = 32
        with self.assertRaisesRegex(ValueError, "lossless"):
            validate_relief(raw)
