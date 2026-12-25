import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, release


class MineOutlineTest(unittest.TestCase):
    def test_only_the_regrown_land_was_added(self):
        first, second = (SITE / "releases" / f"mine-outlines-{version}" for version in ("1.0.0", "1.1.0"))
        names = sorted(path.name for path in first.iterdir())
        self.assertEqual(names, sorted(path.name for path in second.iterdir()))
        for name in names:
            if name != "manifest.json":
                old, new = (json.loads((folder / name).read_bytes())["mines"] for folder in (first, second))
                self.assertEqual(old, [row[:3] + row[4:] for row in new])

    def test_reproduce_and_reject_changed_terms_or_shapes(self):
        version = "mine-outlines-1.1.0"
        initial = SITE / "releases" / version
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            shutil.copytree(initial, source, ignore=shutil.ignore_patterns("manifest.json"))
            self.assertEqual(release(out, version, source), set())
            self.assertEqual((out / version / "manifest.json").read_bytes(),
                             (initial / "manifest.json").read_bytes())
            files = [json.loads(path.read_bytes()) for path in source.iterdir()]
            self.assertEqual(sum(len(each["mines"]) for each in files), 2610)
            with self.assertRaises(FileExistsError):
                release(out, version, source)

            held = source / "s40w080.json"
            raw = held.read_bytes()

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(Path(tmp) / "refused", "mine-outlines-1.1.1", source)
                shutil.rmtree(Path(tmp) / "refused", ignore_errors=True)

            reject(lambda info: info.update(licence="CC BY 4.0"), "metadata")
            reject(lambda info: info.update(credit="Xu et al."), "metadata")
            reject(lambda info: info.update(changes=""), "metadata")
            reject(lambda info: info.update(square="n00e000"), "square")
            reject(lambda info: info["ends"].pop(), "steps")
            reject(lambda info: info["mines"][0].__setitem__(1, -1), "Unexpected mine")
            reject(lambda info: info["mines"][0][2].pop(), "Unexpected mine")
            reject(lambda info: info["mines"][0][3].pop(), "Unexpected mine")
            reject(lambda info: info["mines"][0].pop(3), "Unexpected mine")
            reject(lambda info: info["mines"][0][4].clear(), "Unexpected mine")
            reject(lambda info: info["mines"][0][4][0].pop(), "Unexpected ring")
            reject(lambda info: info["mines"][0][4][0].__setitem__(2, 0.5), "Unexpected ring")
            reject(lambda info: info["mines"][0][4][0].__setitem__(2, 60000), "outside")
            reject(lambda info: info["mines"].append(info["mines"][0]), "repeated")
            reject(lambda info: info["mines"].clear(), "Missing")
            held.write_bytes(raw)
            held.rename(source / "chile.json")
            with self.assertRaisesRegex(ValueError, "square name"):
                release(Path(tmp) / "refused", "mine-outlines-1.1.1", source)
            (out / version / "s40w080.json").write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
