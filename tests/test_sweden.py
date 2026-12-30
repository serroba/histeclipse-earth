import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class SwedenTest(unittest.TestCase):
    version = "se-balances-1.0.0"
    published = SITE / "releases" / version

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "releases"
        self.stage = self.root.parent / "stage"
        shutil.copytree(self.published, self.stage, ignore=shutil.ignore_patterns("manifest.json"))
        self.notes = self.stage / "sources.json"
        self.data = self.stage / "se-balances.csv"

    def test_reproduce_check_integrity_and_keep_immutable(self):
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

    def test_scope_trade_and_overlap(self):
        rows = {int(row["year"]): row for row in csv.DictReader(self.data.read_text().splitlines())}
        self.assertEqual(len(rows), 56)
        self.assertEqual(sum(row.count("..") for row in self.data.read_text().splitlines()), 54)
        self.assertEqual(rows[1982]["final_other_TWh"], "..")
        self.assertEqual(rows[1989]["supply_wind_TWh"], "0.000")
        self.assertEqual(rows[1989]["un_supply_TJ"], "")
        self.assertEqual(rows[2010]["supply_solar_TWh"], "..")
        self.assertEqual(rows[2020]["supply_TWh"], "505.129")
        self.assertEqual(rows[2024]["electricity_net_imports_TWh"], "-33.401")
        self.assertEqual(rows[2024]["final_TWh"], "353.265")
        self.assertEqual(rows[2024]["un_final_TJ"], "1262778.316")
        self.assertEqual(rows[2025]["un_final_TJ"], "")

    def test_reject_lost_credits_or_notes(self):
        for key in ("credits", "supplyNotes", "finalNotes", "inputs", "sources"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "provenance"):
                meta = json.loads((self.published / self.notes.name).read_bytes())
                meta[key] = []
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)

    def test_reject_inconsistent_rows_even_with_new_digest(self):
        original = self.data.read_text()
        for before, after in [("1970,", "1971,"), ("year,", "year,extra,"),
                              ("..,", "0.000,"), ("-33.401", "33.401"),
                              ("353.265", "353.465"), ("1262778.316", ""),
                              ("1262778.316", "-1.000"), ("512.072", "NaN")]:
            with self.subTest(after=after), self.assertRaises(ValueError):
                self.data.write_text(original.replace(before, after, 1))
                meta = json.loads(self.notes.read_bytes())
                meta["sha256"] = digest(self.data.read_bytes())
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)
