import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class GroundTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_grid_or_tiles(self):
        published = SITE / "releases"
        version = "ground-1.0.0"
        initial = published / version
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            grid = source / "manifest.json"
            shutil.copy(initial / "ground-grid.json", grid)
            lists = sorted(initial.glob("ground-??.json"))
            self.assertEqual([p.stem[-2:] for p in lists],
                             ["a1", "a2", "b1", "b2", "c1", "c2", "d1", "d2"])
            for each in lists:
                info = json.loads(each.read_bytes())
                self.assertIn("NASA", info["credit"])
                for x, y, size, sha in info["tiles"]:
                    tile = source / f"5/{x}/{y}.webp"
                    tile.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(published / "objects" / f"{sha}.webp", tile)
                    self.assertEqual(tile.stat().st_size, size)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 2048)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(message):
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "ground-1.0.1", source)
                shutil.rmtree(out / "ground-1.0.1", ignore_errors=True)

            kept = grid.read_bytes()
            grid.write_bytes(kept.replace(b"21600x21600.A1", b"21600x21600.B1"))
            reject("grid")
            grid.write_bytes(kept)
            tile = source / "5/0/0.webp"
            ground = tile.read_bytes()
            # The terrain is lossless and of another size: not a picture of the ground.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile.write_bytes((published / "objects" / f"{relief[3]}.webp").read_bytes())
            reject("lossy WebP")
            tile.write_bytes(ground[:26] + bytes([164]) + ground[27:])
            reject("dimensions")
            tile.unlink()
            reject("Missing or extra")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
