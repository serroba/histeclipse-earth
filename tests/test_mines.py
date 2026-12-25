import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class MineTest(unittest.TestCase):
    def test_the_first_release_still_builds(self):
        version = "mines-1.0.0"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(release(out, version, SITE / "releases" / version), set())
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (SITE / "releases" / version / "manifest.json").read_bytes())

    def test_only_the_regrown_land_was_added(self):
        old, new = (json.loads((SITE / "releases" / version / "mined-land.json").read_bytes())
                    for version in ("mines-1.0.0", "mines-1.1.0"))
        self.assertEqual({name for name in new if new[name] != old.get(name)},
                         {"schemaVersion", "note", "cellsRegrown"})

    def test_reproduce_and_reject_changed_terms_or_rows(self):
        version = "mines-1.1.0"
        initial = SITE / "releases" / version
        raw = (initial / "mined-land.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "mined-land.json"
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
                    release(out, "mines-1.1.1", source)

            reject(lambda info: info.update(licence="CC BY 4.0"), "metadata")
            reject(lambda info: info.update(credit="Xu et al."), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info["ends"].pop(), "steps")
            reject(lambda info: info["cells"][0].append(1), "Unexpected cell")
            reject(lambda info: info["cells"][0].__setitem__(0, 91), "Unexpected cell")
            reject(lambda info: info["cells"][0].__setitem__(4, -1), "Unexpected cell")
            reject(lambda info: info["cells"].append([10, 10, 0]), "Unexpected cell")
            reject(lambda info: info["regrown"].pop(), "Unexpected totals")
            reject(lambda info: info["cells"].pop(0), "disagree")
            reject(lambda info: info["countries"][0]["cleared"].__setitem__(0, 10**6), "disagree")
            reject(lambda info: info.pop("cellsRegrown") and info.update(cellsRegrown=[]), "regrown cell")
            reject(lambda info: info["cellsRegrown"][0].append(1), "regrown cell")
            reject(lambda info: info["cellsRegrown"][0].__setitem__(1, -1), "regrown cell")
            reject(lambda info: info["cellsRegrown"].__setitem__(0, [0, 0]), "regrown cell")
            reject(lambda info: info["cellsRegrown"][0].__setitem__(1, 10**6), "Regrown totals")
            (out / version / "mined-land.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
