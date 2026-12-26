import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class FertiliserTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_years_or_pictures(self):
        published = SITE / "releases"
        version = "fertiliser-1.0.0"
        initial = published / version
        raw = (initial / "fertiliser.json").read_bytes()
        nutrients = json.loads(raw)["nutrients"]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "fertiliser.json"
            held.write_bytes(raw)
            for name, nutrient in nutrients.items():
                (source / name).mkdir()
                for year, size, sha in nutrient["years"]:
                    image = (published / "objects" / f"{sha}.webp").read_bytes()
                    self.assertEqual(len(image), size)
                    (source / name / f"{year}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 2 * 53)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "fertiliser-1.0.1", source)

            def row(info, name="nitrogen"):
                return info["nutrients"][name]["years"][0]

            reject(lambda info: info.update(licence="CC0"), "metadata")
            reject(lambda info: info.update(credit="Lu"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(rows=354), "metadata")
            reject(lambda info: info["nutrients"].pop("phosphorus"), "metadata")
            reject(lambda info: info["nutrients"]["nitrogen"].update(most=0.5), "year of nitrogen")
            # A year before the record begins is refused.
            reject(lambda info: row(info).__setitem__(0, 1960), "year of nitrogen")
            reject(lambda info: row(info, "phosphorus").pop(), "year of phosphorus")
            reject(lambda info: row(info).__setitem__(1, 5), "Corrupt nitrogen for 1961")
            extra = source / "phosphorus" / "1960.webp"
            extra.write_bytes(b"extra")
            reject(lambda info: None, "Missing or extra year of phosphorus")
            extra.unlink()
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "nitrogen" / "1961.webp").write_bytes(tile)
            reject(lambda info: row(info).__setitem__(slice(1, 3), [len(tile), digest(tile)]),
                   "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
