"""End-to-end checks for a checksum-valid vintage with a missing regional CPI."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from region_panel import ROOT


class MissingRegionalCpiCliTests(unittest.TestCase):
    def test_april_with_missing_or_unreturned_current_or_prior(self):
        cases = (
            ("CAR", "2026-04", "missing", "CAR unavailable; Ilocos 7.3%", 94),
            ("Ilocos", "2025-04", "unreturned", "CAR 7.6%; Ilocos unavailable", 93),
        )
        for region, month, status, summary, comparable in cases:
            with self.subTest(region=region, month=month), TemporaryDirectory() as td:
                root = Path(td)
                for script in ("basket_case.py", "region_panel.py"):
                    shutil.copyfile(ROOT / script, root / script)
                (root / "data").mkdir()
                (root / "outputs").mkdir()
                shutil.copyfile(ROOT / "data" / "cpi.csv", root / "data" / "cpi.csv")
                data = root / "data" / "regional-cpi.csv"
                with (ROOT / "data" / data.name).open(encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream)
                    fields = reader.fieldnames
                    rows = list(reader)
                cell, = [r for r in rows if (r["region"], r["month"]) == (region, month)]
                cell.update(status=status, cpi="")
                with data.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fields, lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(rows)
                meta = json.loads((ROOT / "data" / "regional-vintage.json").read_text())
                meta["sha256"] = hashlib.sha256(data.read_bytes()).hexdigest()
                (root / "data" / "regional-vintage.json").write_text(json.dumps(meta), encoding="utf-8")
                proc = subprocess.run([sys.executable, "region_panel.py"], cwd=root,
                                      capture_output=True, text=True, check=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(summary, proc.stdout)
                self.assertIn(f"/ {comparable} comparable months", proc.stdout)
                with (root / "outputs" / "region-local.csv").open(encoding="utf-8", newline="") as stream:
                    rates = list(csv.DictReader(stream))
                self.assertEqual(len(rates), 95)
                april, = [r for r in rates if r["month"] == "2026-04"]
                self.assertEqual(april[f"{region}_yoy_pct"], "")
                other = "Ilocos" if region == "CAR" else "CAR"
                self.assertTrue(april[f"{other}_yoy_pct"])
                self.assertEqual(sum(all(v != "" for v in row.values()) for row in rates), comparable)
