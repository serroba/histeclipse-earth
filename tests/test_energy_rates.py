import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class EnergyRateTest(unittest.TestCase):
    version = "energy-rates-1.0.0"
    published = SITE / "releases" / version

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "releases"
        self.stage = self.root.parent / "stage"
        shutil.copytree(self.published, self.stage, ignore=shutil.ignore_patterns("manifest.json"))
        self.notes = self.stage / "sources.json"
        self.data = self.stage / "energy-rates.csv"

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

    def test_dated_denominators_and_energy_stages(self):
        rows = {int(row["year"]): row for row in csv.DictReader(self.data.read_text().splitlines())}
        self.assertEqual(len(rows), 77)
        self.assertEqual(rows[1949]["US_population"], "149304000")
        self.assertEqual(rows[1949]["US_population_source"], "P25-465")
        self.assertEqual(rows[1950]["US_population_source"], "HS-1")
        self.assertEqual(rows[1979]["US_population_source"], "HS-1")
        self.assertEqual(rows[1980]["US_population_source"], "WDI")
        self.assertEqual(rows[1997]["US_population"], "272657000")
        self.assertEqual(rows[1969]["SE_population"], "")
        self.assertEqual(rows[1970]["SE_population"], "8042801")
        self.assertEqual(rows[1989]["SE_international_aviation"], "included")
        self.assertEqual(rows[1990]["SE_international_aviation"], "excluded")
        self.assertEqual(rows[2000]["days"], "366")
        self.assertEqual(rows[2024]["US_primary_W_per_person"], "9283.1430")
        self.assertEqual(rows[2024]["SE_supply_W_per_person"], "5515.3829")
        self.assertEqual(rows[2024]["SE_final_W_per_person"], "3804.9176")

    def test_reject_mismatches_even_after_updating_digest(self):
        original = self.data.read_text()
        for before, after in [("1949,365", "1948,366"), ("2000,366", "2000,365"),
                              ("149304000", "0"), ("HS-1", "WDI"), ("6916.4565", "6916.4566"),
                              ("8042801", "149304000"), ("included", "excluded"),
                              ("1843459.200", "1271754.000"), ("3804.9176", "5515.3829"),
                              ("1949,365,", "1949,365,0,"), ("year,", "year,year,")]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                self.data.write_text(original.replace(before, after, 1))
                meta = json.loads(self.notes.read_bytes())
                meta["sha256"] = digest(self.data.read_bytes())
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)

    def test_reject_altered_inputs_and_lost_credits(self):
        for key in ("credits", "US", "SE", "inputs", "limits", "populationSha256", "source_hash"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                meta = json.loads((self.published / self.notes.name).read_bytes())
                if key == "source_hash":
                    meta["inputs"][0]["sha256"] = "0" * 64
                else:
                    meta[key] = []
                self.notes.write_text(json.dumps(meta))
                release(self.root, self.version, self.stage)
