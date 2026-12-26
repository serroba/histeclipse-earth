import json
import tempfile
import unittest
import zlib
from pathlib import Path

from scripts.enso import SITE, digest, release


class MoonImpactTest(unittest.TestCase):
    def test_reproduce_and_reject_changed_terms_or_run(self):
        version = "moon-impact-1.0.0"
        initial = SITE / "releases" / version
        raw = (initial / "moon-impact.json").read_bytes()
        run = (initial / "canonical.bin").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data"
            out = Path(tmp) / "releases"
            source.mkdir()
            held = source / "moon-impact.json"
            held.write_bytes(raw)
            (source / "canonical.bin").write_bytes(run)
            self.assertEqual(release(out, version, source), set())
            for name in ("manifest.json", "canonical.bin"):
                self.assertEqual((out / version / name).read_bytes(), (initial / name).read_bytes())
            self.assertEqual(release(out, version), set())
            with self.assertRaises(FileExistsError):
                release(out, version, source)

            def reject(change, message):
                info = json.loads(raw)
                change(info)
                held.write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError, message):
                    release(out, "moon-impact-1.0.1", source)

            reject(lambda info: info.update(licence="CC BY 4.0"), "metadata")
            reject(lambda info: info.update(credit="histeclipse"), "metadata")
            reject(lambda info: info.update(note=""), "metadata")
            reject(lambda info: info["run"].update(path="../canonical.bin"), "Unexpected impact run")
            reject(lambda info: info["run"].update(sha256="0" * 64), "Content mismatch")
            reject(lambda info: info.update(drawn=1), "Unexpected impact run")
            reject(lambda info: info.update(last=0), "Unexpected impact run")
            # Its digest right, but not a whole run.
            short = zlib.compress(zlib.decompress(run)[:-4])
            (source / "canonical.bin").write_bytes(short)
            reject(lambda info: info["run"].update(bytes=len(short), sha256=digest(short)),
                   "Unexpected impact run")

            published = out / version / "canonical.bin"
            published.write_bytes(run + b" ")
            with self.assertRaisesRegex(ValueError, "Content mismatch"):
                release(out, version)
            published.write_bytes(run)
            (out / version / "extra.bin").write_bytes(b" ")
            with self.assertRaisesRegex(ValueError, "Unexpected release files"):
                release(out, version)


if __name__ == "__main__":
    unittest.main()
