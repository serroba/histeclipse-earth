import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class OzoneTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_days_or_pictures(self):
        published = SITE / "releases"
        version = "ozone-1.0.0"
        initial = published / version
        raw = (initial / "ozone.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "ozone.json"
            held.write_bytes(raw)
            for each in json.loads(raw)["pictures"]:
                image = (published / "objects" / f"{each['sha256']}.webp").read_bytes()
                self.assertEqual(len(image), each["bytes"])
                (source / f"{each['first']}.webp").write_bytes(image)
            objects = release(out, version, source)
            self.assertEqual(len(objects), 46)
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), objects)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "ozone-1.0.1", source)

            credit = json.loads(raw)["credit"]
            reject(lambda info: info.update(licence="CC0 1.0"), "metadata")
            reject(lambda info: info.update(credit=credit.split(" Contains")[0]), "metadata")
            reject(lambda info: info.update(credit=credit.replace("acp-19", "")), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(units="km"), "metadata")
            reject(lambda info: info["raster"]["images"][0]["grid"].update(rows=62), "grid")
            reject(lambda info: info["raster"]["images"][0].update(stack="hours"), "grid")
            reject(lambda info: info["pictures"][3].update(first="2004-11-01"), "Unexpected picture")
            reject(lambda info: info["pictures"][3].update(days=91), "Unexpected picture")
            reject(lambda info: info["pictures"][3].pop("days"), "Unexpected picture")
            reject(lambda info: info["pictures"].pop(), "Unexpected picture")
            reject(lambda info: info.update(pictures=info["pictures"][:-2]), "Missing or extra picture")
            reject(lambda info: info["pictures"][0].update(bytes=5), "Corrupt ozone for 2003-07-01")
            # A picture of another size, honestly listed, is refused all the same.
            relief = json.loads((published / "relief-1.0.0/relief-4.json").read_bytes())["tiles"][0]
            tile = (published / "objects" / f"{relief[3]}.webp").read_bytes()
            (source / "2003-07-01.webp").write_bytes(tile)
            reject(lambda info: info["pictures"][0].update(bytes=len(tile), sha256=digest(tile)),
                   "dimensions")
            next(iter(objects)).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
