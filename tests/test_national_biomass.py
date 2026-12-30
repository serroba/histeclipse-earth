import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class NationalBiomassTest(unittest.TestCase):
    version = "national-biomass-1.0.0"
    published = SITE / "releases" / version

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "releases"
        self.stage = self.root.parent / "stage"
        shutil.copytree(self.published, self.stage, ignore=shutil.ignore_patterns("manifest.json"))
        self.notes = self.stage / "sources.json"
        self.data = self.stage / "biomass.csv"

    def test_reproduce_and_preserve_release(self):
        self.assertEqual(release(self.root, self.version, self.stage), set())
        self.assertEqual(release(self.root, self.version), set())
        folder = self.root / self.version
        for path in self.published.iterdir():
            self.assertEqual(path.read_bytes(), (folder / path.name).read_bytes())
        with self.assertRaises(FileExistsError):
            release(self.root, self.version, self.stage)
        (folder / self.data.name).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checksum"):
            release(self.root, self.version)

    def test_input_output_households_zeros_and_gaps(self):
        rows = {(r["area"], r["year"]): r for r in csv.DictReader(self.data.read_text().splitlines())}
        self.assertEqual(len(rows), 6993)
        self.assertEqual(rows["004", "1990"]["5110_085CH_status"], "E")
        self.assertEqual(rows["344", "1990"]["name"], "China, Hong Kong Special Administrative Region")
        self.assertEqual(rows["076", "2023"]["5110_085CH_tj"], "324059.40000000000315")
        self.assertEqual(rows["076", "2023"]["5160_01_tj"], "194585.7465")
        self.assertEqual(rows["076", "2023"]["5160_1231_tj"], "15551.692")
        self.assertEqual(rows["064", "2023"]["5110_085CH_tj"], "0")
        self.assertEqual(rows["064", "2023"]["5110_085CH_status"], "A")
        self.assertEqual(rows["208", "2023"]["5110_085CH_tj"], "")
        self.assertEqual(rows["208", "2023"]["5110_085CH_status"], "")
        self.assertTrue(all(not r[p + "_1231_tj"] for r in rows.values() for p in ("5120", "5140")))

    def test_reject_mismatches_even_with_updated_digest(self):
        original = self.data.read_text()
        for before, after in [("5110_01_tj", "5110_12_tj"), ("1990,", "1989,"), ("1991,", "1990,"),
                              ("004,", "000,"), ("6314.25816,A", ",A"), ("6314.25816,A", "6314.25816,"),
                              ("6314.25816,A", "6314.25816,X"), ("6314.25816,A", "NaN,A"),
                              ("2137.26114,E", "-2137.26114,E"), ("2137.26114,E", "0,E")]:
            with self.subTest(before=before, after=after), self.assertRaises(ValueError):
                self.data.write_text(original.replace(before, after, 1))
                meta = json.loads(self.notes.read_bytes())
                meta["sha256"] = digest(self.data.read_bytes())
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)

    def test_require_attribution_and_caveats(self):
        for key in ("credit", "licence", "terms", "sdmxTest", "checks", "limits", "columns", "conversion"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                meta = json.loads((self.published / self.notes.name).read_bytes())
                meta[key] = ""
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)
