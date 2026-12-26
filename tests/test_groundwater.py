import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class GroundwaterTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_or_rows(self):
        version = "groundwater-1.0.0"
        initial = SITE / "releases" / version
        raw = (initial / "groundwater.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "groundwater.json"
            held.write_bytes(raw)
            self.assertEqual(release(out, version, source), set())
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            with self.assertRaises(FileExistsError):
                release(out, version, source)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "groundwater-1.0.1", source)

            reject(lambda info: info.update(licence="CC0"), "metadata")
            reject(lambda info: info.update(credit="Jasechko"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info["aquifers"].pop(), "Unexpected aquifers")
            reject(lambda info: info["aquifers"][0].__setitem__(1, 9), "Unexpected trend")
            reject(lambda info: info["aquifers"][0][3][0].pop(), "Unexpected outline")
            reject(lambda info: info["aquifers"][0][3][0].__setitem__(0, 9900), "off the map")
            reject(lambda info: info["squares"].reverse(), "out of order")
            reject(lambda info: info["squares"][0][3].pop(), "Unexpected square")
            reject(lambda info: info["squares"][0][3].__setitem__(50, 4), "Unexpected change")
            reject(lambda info: info["squares"][0][3].__setitem__(0, 0.5), "Unexpected change")
            (out / version / "groundwater.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
