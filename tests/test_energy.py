import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.enso import SITE, digest, release


class EnergyTest(unittest.TestCase):
    version = "energy-1.0.0"
    published = SITE / "releases" / version

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "releases"
        self.stage = Path(temporary.name) / "stage"
        shutil.copytree(self.published, self.stage, ignore=shutil.ignore_patterns("manifest.json"))
        self.audit = self.stage / "manifest.json"
        (self.stage / "energy.json").rename(self.audit)

    def test_reproduce_and_pin_every_area(self):
        self.assertEqual(release(self.root, self.version, self.stage), set())
        self.assertEqual(release(self.root, self.version), set())
        manifest = (self.root / self.version / "manifest.json").read_bytes()
        self.assertEqual(manifest, (self.published / "manifest.json").read_bytes())
        entries = {item["id"] for item in json.loads(manifest)["datasets"]}
        areas = json.loads(self.audit.read_bytes())["files"]
        self.assertEqual(len(areas), 218)
        self.assertEqual(entries, {"energy", *areas})
        with self.assertRaises(FileExistsError):
            release(self.root, self.version, self.stage)
        heat = json.loads((self.stage / "268.json").read_bytes())["series"]["heat"]
        self.assertEqual(heat["tj"][:10], [None] * 9 + [0])
        self.assertNotIn(1999, heat["estimates"])

    def test_reject_changed_source_or_area(self):
        info = json.loads(self.audit.read_bytes())
        for key, value in [("licence", ""), ("files", {"../208": {}})]:
            self.audit.write_text(json.dumps({**info, key: value}))
            with self.assertRaisesRegex(ValueError, "metadata|reporting area"):
                release(self.root, self.version, self.stage)
            shutil.rmtree(self.root, ignore_errors=True)
        self.audit.write_text(json.dumps(info))
        (self.stage / "004.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "file mismatch"):
            release(self.root, self.version, self.stage)

    def test_invalid_even_when_checksum_updated(self):
        path = self.stage / "004.json"
        data = json.loads(path.read_bytes())
        data["series"]["final"]["tj"][0] = -1
        raw = json.dumps(data).encode()
        path.write_bytes(raw)
        info = json.loads(self.audit.read_bytes())
        info["files"]["004"] = {"bytes": len(raw), "sha256": digest(raw)}
        self.audit.write_text(json.dumps(info))
        with self.assertRaisesRegex(ValueError, "Invalid final"):
            release(self.root, self.version, self.stage)


class DenmarkTest(EnergyTest):
    version = "energy-1.1.0"
    published = SITE / "releases" / version

    def test_only_denmark_gains_series(self):
        before = EnergyTest.published
        audit = json.loads(self.audit.read_bytes())
        old = json.loads((before / "energy.json").read_bytes())
        self.assertEqual(set(old["files"]), set(audit["files"]))
        for area, pin in old["files"].items():
            if area != "208":
                self.assertEqual(audit["files"][area], pin)
        original = json.loads((before / "208.json").read_bytes())["series"]
        current = json.loads((self.stage / "208.json").read_bytes())["series"]
        self.assertEqual({k: current[k] for k in original}, original)
        self.assertEqual(set(current) - set(original), set(audit["denmark"]["series"]))
        self.assertEqual(len(audit["denmark"]["series"]), 31)
        self.assertEqual(audit["denmark"]["observations"], 9944)
        self.assertEqual(current["chpCoalPeatProducts"]["tj"].count(None), 33)

    def test_danish_supply_and_uses_close_within_one_gigajoule(self):
        columns = json.loads((self.stage / "208.json").read_bytes())["series"]
        for i in range(35):
            row = {name: round(1000 * col["tj"][i]) for name, col in columns.items()
                   if col["tj"][i] is not None}
            with self.subTest(year=1990 + i):
                supply = (row["primaryProduction"] + row["imports"] + row["exports"] +
                          row["marineBunkers"] + row["aviationBunkers"] + row["stockChanges"])
                consumption = (row["supply"] - row["statisticalDifference"] + row["transfers"] +
                               row["transformation"] + row["ownUse"] + row["losses"])
                self.assertAlmostEqual(supply, row["supply"], delta=1)
                self.assertAlmostEqual(consumption, row["consumption"], delta=1)
                self.assertAlmostEqual(row["consumption"] - row["nonEnergyUse"],
                                       row["final"], delta=1)

    def test_reject_mismatched_transaction_count(self):
        info = json.loads(self.audit.read_bytes())
        info["denmark"]["counts"]["exports"] -= 1
        self.audit.write_text(json.dumps(info))
        with self.assertRaisesRegex(ValueError, "observation counts"):
            release(self.root, self.version, self.stage)
