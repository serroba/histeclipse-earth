import json
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, months, put, release, validate_image, verify


class EarthTest(unittest.TestCase):
    def test_months(self):
        self.assertEqual(list(months("1999-12", "2000-01")), ["1999-12", "2000-01"])
        with self.assertRaises(ValueError):
            list(months("1981-09", "1981-08"))

    def test_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tile"
            put(path, b"original", True)
            put(path, b"original", True)
            with self.assertRaises(ValueError):
                put(path, b"changed", True)
            self.assertEqual(path.read_bytes(), b"original")

    def test_grid(self):
        raw = next((SITE / "releases/objects").glob("*.png")).read_bytes()
        with self.assertRaises(ValueError):
            validate_image(raw, (1, 1))
        with self.assertRaises(ValueError):
            validate_image(b"wrong", (1, 1))

    def test_rebuild_and_rollback(self):
        root = SITE / "releases"
        initial = root / "1.0.0"
        with tempfile.TemporaryDirectory() as temp:
            site = Path(temp) / "site"
            source = Path(temp) / "input"
            out = site / "releases"
            for entry in json.loads((initial / "manifest.json").read_bytes())["datasets"]:
                data = (initial / entry["file"]).read_bytes()
                self.assertEqual(digest(data), entry["sha256"])
                series = entry["id"].rsplit("-", 1)[0] if "months" in json.loads(data) else entry["id"]
                folder = source / series
                folder.mkdir(parents=True, exist_ok=True)
                if series == entry["id"]:
                    (folder / "index.json").write_bytes(data)
                else:
                    for month, _, sha in json.loads(data)["months"]:
                        (folder / f"{month}.png").write_bytes((root / "objects" / f"{sha}.png").read_bytes())
            old = release(out, "1.0.0", source)
            self.assertEqual(len(old), 2074)
            self.assertEqual((out / "1.0.0/manifest.json").read_bytes(), (initial / "manifest.json").read_bytes())
            with self.assertRaises(FileExistsError):
                release(out, "1.0.0", source)
            # A metadata correction must reuse every object and leave the old release readable.
            header = source / "enso-sst/index.json"
            header.write_bytes(header.read_bytes() + b"\n")
            self.assertEqual(release(out, "1.0.1", source), old)
            verify(site)
            next(iter(old)).write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "Corrupt"):
                verify(site)
