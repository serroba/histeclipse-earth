import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class FlareTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_or_rows(self):
        version = "flares-1.0.0"
        initial = SITE / "releases" / version
        raw = (initial / "flares.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "flares.json"
            held.write_bytes(raw)
            self.assertEqual(release(out, version, source), set())
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            self.assertEqual(release(out, version), set())
            with self.assertRaises(FileExistsError):
                release(out, version, source)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "flares-1.0.1", source)

            reject(lambda info: info.update(licence="CC BY 4.0"), "metadata")
            reject(lambda info: info.update(credit="VIIRS"), "metadata")
            reject(lambda info: info["world"].pop(), "totals")
            reject(lambda info: info["flares"][0].pop(), "Unexpected flare")
            reject(lambda info: info["flares"][0].__setitem__(0, 91), "Unexpected flare")
            reject(lambda info: info["flares"][0].__setitem__(3, -1), "Unexpected flare")
            (out / version / "flares.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
