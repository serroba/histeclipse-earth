import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class NightLightsTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_years_or_pictures(self):
        published = SITE / "releases"
        version = "night-lights-1.0.0"
        initial = published / version
        raw = (initial / "night-lights.json").read_bytes()
        rows = json.loads(raw)["years"]
        self.assertEqual([rows[0][0], rows[-1][0]], [1992, 2024])
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "night-lights.json"
            held.write_bytes(raw)
            for year, size, sha, _ in rows:
                image = (published / "objects" / f"{sha}.webp").read_bytes()
                self.assertEqual(len(image), size)
                (source / f"{year}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), len(rows))
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "night-lights-1.0.1", source)

            reject(lambda info: info.update(licence="CC0"), "metadata")
            reject(lambda info: info.update(credit="Li"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(columns=1800), "metadata")
            reject(lambda info: info["years"].reverse(), "Unexpected year")
            reject(lambda info: info["years"][0].pop(), "Unexpected year")
            reject(lambda info: info["years"][0].__setitem__(3, 80), "Unexpected year")
            reject(lambda info: info.update(olderTo=2024), "Unexpected year")
            reject(lambda info: info["years"].pop(), "Missing or extra")
            reject(lambda info: info["years"][0].__setitem__(1, 5), "Corrupt night lights for 1992")
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "1992.webp").write_bytes(tile)
            reject(lambda info: info["years"][0].__setitem__(slice(1, 3), [len(tile), digest(tile)]),
                   "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt night lights"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
