import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class WellTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_or_rows(self):
        version = "wells-1.0.0"
        initial = SITE / "releases" / version
        raw = (initial / "wells.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "wells.json"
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
                    release(out, "wells-1.0.1", source)

            reject(lambda info: info.update(licence="CC BY-NC 4.0"), "metadata")
            reject(lambda info: info.update(credit="OGIM"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info["decades"].pop(), "decades")
            reject(lambda info: info["cells"][0].append(1), "Unexpected cell")
            reject(lambda info: info["cells"][0].__setitem__(0, 91), "Unexpected cell")
            reject(lambda info: info["cells"][0].__setitem__(4, -1), "Unexpected cell")
            reject(lambda info: info["cells"].append([10, 10, 0]), "Unexpected cell")
            reject(lambda info: info["cells"].pop(), "disagree")
            reject(lambda info: info["countries"][0].update(undated=0), "disagree")
            (out / version / "wells.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
