import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class CurrentTest(unittest.TestCase):
    def test_reproduce_both_depths_and_reject_missing_or_uncredited_data(self):
        root = SITE / "releases"
        version = "currents-1.0.0"
        initial = root / version
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            for depth in ("surface", "1500m"):
                folder = source / "ocean-currents" / depth
                folder.mkdir(parents=True)
                for index in initial.glob(f"ocean-currents-{depth}-*.json"):
                    for month, _, sha in json.loads(index.read_bytes())["months"]:
                        image = root / "objects" / f"{sha}.png"
                        (folder / f"{month}.png").write_bytes(image.read_bytes())
                self.assertEqual(len(list(folder.glob("*.png"))), 984)
            header = source / "ocean-currents/index.json"
            header.write_bytes((initial / "ocean-currents.json").read_bytes())
            images = release(out, version, source)
            self.assertEqual(len(images), 1968)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, "currents-1.0.1", source), images)
            self.assertEqual(release(out, version), images)
            (source / "ocean-currents/surface/1940-01.png").unlink()
            with self.assertRaisesRegex(ValueError, "Missing or extra"):
                release(out, "currents-1.0.2", source)
            info = json.loads(header.read_bytes())
            info["licence"] = "none stated"
            header.write_text(json.dumps(info))
            with self.assertRaisesRegex(ValueError, "metadata"):
                release(out, "currents-1.0.3", source)
