import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class ForestLossTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_years_or_pictures(self):
        published = SITE / "releases"
        version = "forest-loss-1.0.0"
        initial = published / version
        raw = (initial / "forest-loss.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "forest-loss.json"
            held.write_bytes(raw)
            for year, size, sha in json.loads(raw)["years"]:
                image = (published / "objects" / f"{sha}.webp").read_bytes()
                self.assertEqual(len(image), size)
                (source / f"{year}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 25)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "forest-loss-1.0.1", source)

            reject(lambda info: info.update(licence="CC0 1.0"), "metadata")
            reject(lambda info: info.update(credit=json.loads(raw)["credit"].replace("UMD", "")), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(rows=721), "metadata")
            reject(lambda info: info.update(sources=["globalForestChange"]), "metadata")
            reject(lambda info: info["years"][14].__setitem__(0, 2018), "Unexpected year")
            reject(lambda info: info["years"][0].pop(), "Unexpected year")
            reject(lambda info: info["years"].pop(), "Missing or extra year")
            reject(lambda info: info["years"][0].__setitem__(1, 5), "Corrupt forest loss for 2001")
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "2001.webp").write_bytes(tile)
            reject(lambda info: info["years"][0].__setitem__(slice(1, 3), [len(tile), digest(tile)]),
                   "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
