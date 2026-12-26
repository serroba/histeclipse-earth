import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class OceanAcidityTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_years_or_pictures(self):
        published = SITE / "releases"
        version = "ocean-acidity-1.0.0"
        initial = published / version
        raw = (initial / "ocean-acidity.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "ocean-acidity.json"
            held.write_bytes(raw)
            for year, size, sha in json.loads(raw)["years"]:
                image = (published / "objects" / f"{sha}.webp").read_bytes()
                self.assertEqual(len(image), size)
                (source / f"{year}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 42)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "ocean-acidity-1.0.1", source)

            reject(lambda info: info.update(licence="CC BY 4.0"), "metadata")
            reject(lambda info: info.update(credit="Gregor"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(rows=181), "metadata")
            reject(lambda info: info["scales"].update(ph=[7, 9]), "metadata")
            # 1982 has no January in the source, so it is no whole year.
            reject(lambda info: info["years"][0].__setitem__(0, 1982), "Unexpected year")
            reject(lambda info: info["years"][0].pop(), "Unexpected year")
            reject(lambda info: info["years"].pop(), "Missing or extra year")
            reject(lambda info: info["years"][0].__setitem__(1, 5), "Corrupt ocean acidity for 1983")
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "1983.webp").write_bytes(tile)
            reject(lambda info: info["years"][0].__setitem__(slice(1, 3), [len(tile), digest(tile)]),
                   "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
