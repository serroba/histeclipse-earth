import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class DamTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_or_rows(self):
        version = "dams-1.0.0"
        initial = SITE / "releases" / version
        raw = (initial / "dams.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "dams.json"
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
                    release(out, "dams-1.0.1", source)

            reject(lambda info: info.update(licence="CC0"), "metadata")
            reject(lambda info: info.update(credit="GDW"), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info["dated"][0].__setitem__(0, 91), "Unexpected dam")
            reject(lambda info: info["dated"][0].__setitem__(2, None), "Unexpected dam")
            reject(lambda info: info["standingBy"][0].__setitem__(2, 1900), "Unexpected dam")
            reject(lambda info: info["undated"][0].append(1950), "Unexpected dam")
            reject(lambda info: info["dated"].reverse(), "out of order")
            reject(lambda info: info["gone"].append([0, 1900]), "name or end")
            reject(lambda info: info["named"].reverse(), "name or end")
            reject(lambda info: info["named"][0].update(name=""), "name or end")
            (out / version / "dams.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
