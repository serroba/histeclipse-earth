import csv
import json
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from scripts.enso import SITE, digest, release


class HistoryTest(unittest.TestCase):
    version = "us-history-1.0.0"
    published = SITE / "releases" / version

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "releases"
        self.stage = self.root.parent / "stage"
        shutil.copytree(self.published, self.stage, ignore=shutil.ignore_patterns("manifest.json"))
        self.notes = self.stage / "sources.json"
        self.data = self.stage / "us-history.csv"

    def test_reproduce_and_verify(self):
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

    def test_partial_benchmarks_and_changes_of_scope(self):
        rows = {int(row["year"]): row for row in csv.DictReader(self.data.read_text().splitlines())}
        self.assertEqual(len(rows), 124)
        self.assertEqual(rows[1635]["fuelwood"], "<0.0005")
        self.assertEqual(rows[1800]["primary_total"], "")
        self.assertEqual(rows[1800]["study_wind_PJ"], "2.44")
        self.assertEqual(rows[1805]["period"], "wood_decade")
        self.assertEqual(rows[1850]["primary_total"], "2.357")
        self.assertEqual(rows[1945]["fuelwood"], "1.261")
        self.assertNotIn(1948, rows)
        self.assertEqual(rows[1949]["fuelwood"], "")
        self.assertEqual(rows[1949]["wood_and_derivatives"], "1.549262")
        self.assertEqual(rows[1949]["solar"], "NA")
        self.assertEqual(rows[1949]["nuclear"], "0")
        self.assertEqual(rows[1949]["coke_net_imports"], "-0.006671")
        self.assertEqual(rows[2024]["un_supply_TJ"], "92001307.271")
        self.assertEqual(rows[2025]["un_final_TJ"], "")

    def test_components_reconcile_at_reported_precision(self):
        checks = 0
        for row in csv.DictReader(self.data.read_text().splitlines()):
            if not row["period"]:
                continue
            parts = {
                "primary_total": "fossil nuclear renewable electricity_net_imports",
                "renewable": "hydro geothermal solar wind biomass fuelwood",
                "fossil": "coal gas petroleum coke_net_imports",
                "biomass": "wood_and_derivatives waste biofuels",
            }
            half = Decimal("0.0005" if int(row["year"]) < 1949 else "0.0000005")
            for name, keys in parts.items():
                def measured(key):
                    return row[key] not in ("", "NA", "n/a", "<0.0005")

                if measured(name):
                    values = [Decimal(row[k]) for k in keys.split() if measured(k)]
                    self.assertLessEqual(abs(Decimal(row[name]) - sum(values)), half * (len(values) + 1))
                    checks += 1
        self.assertEqual(checks, 410)

    def test_reject_source_and_coverage_errors_even_with_new_digest(self):
        original = self.data.read_text()
        notes = json.loads(self.notes.read_bytes())
        for before, after in [("1800,,", "1800,annual,"), ("1800,,", "1800,,1"),
                              ("2.44,1.2,3", "2.44,,3"), ("92001307.271", "-1"),
                              ("94.601535", "NaN"), ("year,period", "year,period,extra")]:
            with self.subTest(after=after), self.assertRaises(ValueError):
                self.data.write_text(original.replace(before, after))
                notes["sha256"] = digest(self.data.read_bytes())
                self.notes.write_text(json.dumps(notes))
                release(self.root, self.version, self.stage)
        self.data.write_text(original)
        notes["sha256"] = digest(self.data.read_bytes())
        notes["credits"][1]["terms"] = ""
        self.notes.write_text(json.dumps(notes))
        with self.assertRaisesRegex(ValueError, "provenance"):
            release(self.root, self.version, self.stage)
