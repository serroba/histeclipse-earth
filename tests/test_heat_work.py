import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class HeatWorkTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_levels_or_pictures(self):
        published = SITE / "releases"
        version = "heat-work-1.0.0"
        initial = published / version
        raw = (initial / "heat-work.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "heat-work.json"
            held.write_bytes(raw)
            for level in json.loads(raw)["levels"]:
                warmer, size, sha = level["picture"]
                image = (published / "objects" / f"{sha}.webp").read_bytes()
                self.assertEqual(len(image), size)
                (source / f"{warmer}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 4)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "heat-work-1.0.1", source)

            reject(lambda info: info.update(licence="CC0"), "metadata")
            reject(lambda info: info.update(credit="Parsons"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(rows=360), "metadata")
            reject(lambda info: info.update(most=1800), "metadata")
            reject(lambda info: info["levels"].pop(), "Unexpected level")
            reject(lambda info: info["levels"][1].update(warmer=1.5), "Unexpected level")
            reject(lambda info: info["levels"][1]["picture"].__setitem__(0, 2), "Unexpected level")
            reject(lambda info: info["levels"][2].update(money=0), "Unexpected level")
            # A warmer world that loses fewer hours is a mix-up of the levels.
            reject(lambda info: info["levels"][3].update(lost=300), "Unexpected level")
            reject(lambda info: info["levels"][0]["picture"].__setitem__(1, 5),
                   "Corrupt heat and work for 0")
            extra = source / "4.webp"
            extra.write_bytes(b"extra")
            reject(lambda info: None, "Missing or extra level")
            extra.unlink()
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "0.webp").write_bytes(tile)
            reject(lambda info: info["levels"][0]["picture"].__setitem__(
                slice(1, 3), [len(tile), digest(tile)]), "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
