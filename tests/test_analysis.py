"""Independent fixtures only: none of these invented CPI levels are PSA observations."""

import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from run_analysis import ROOT, run_analysis


def records(place, month, headline, food, transport, housing):
    return [(place, month, category, index) for category, index in
            zip(("all_items", "food", "transport", "housing"),
                (headline, food, transport, housing))]


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "synthetic.csv"
        self.out = self.root / "out"

    def fixture(self, rows):
        with self.source.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(("location", "month", "category", "cpi"))
            writer.writerows(rows)

    def analyze(self, rows, **kwargs):
        self.fixture(rows)
        run_analysis(self.source, self.out, **kwargs)

    def read(self, filename):
        with (self.out / filename).open(encoding="utf-8", newline="") as f:
            raw = list(csv.DictReader(f))
        keys = [(r["location"], r["month"], r["series"]) for r in raw]
        self.assertEqual(keys, sorted(set(keys)), "keys must be unique and sorted")
        return dict(zip(keys, raw))

    def test_hand_calculated_baskets_aggregate_levels_first(self):
        place, prev, now = "Baguio City", "2024-04", "2025-04"
        self.analyze(records(place, prev, 115, 150, 100, 80) +
                     records(place, now, 126.5, 180, 90, 88), start=now)
        rates, qa = self.read("inflation.csv"), self.read("coverage.csv")
        # Headline: (126.5-115)/115. Baseline: prior=60+25+28; current=72+22.5+30.8.
        # Food-heavy: prior=75+25+20; current=90+22.5+22. These are NOT weighted
        # averages of the three individual percentage changes (+20%, -10%, +10%).
        checks = [("all_items", 115, 126.5, 10),
                  ("baseline", 113, 125.3, 100 * 12.3 / 113),
                  ("food_heavy", 120, 134.5, 100 * 14.5 / 120)]
        for series, prev_index, now_index, rate in checks:
            with self.subTest(series=series):
                key = place, now, series
                self.assertAlmostEqual(float(rates[key]["inflation_pct"]), rate, places=6)
                self.assertEqual(float(qa[key]["prior_year_index"]), prev_index)
                self.assertEqual(float(qa[key]["current_index"]), now_index)
                self.assertEqual(qa[key]["status"], "complete")

    def test_gap_never_changes_year_ago_lookup(self):
        # No February 2023 anywhere; February 2024 must NOT use January/March 2023.
        days = [f"2023-{m:02}" for m in range(1, 13) if m != 2] + ["2024-01", "2024-02"]
        self.analyze([("Pangasinan", day, "all_items", 100 if day < "2024" else 95)
                      for day in days])
        rate, qa = self.read("inflation.csv"), self.read("coverage.csv")
        self.assertEqual(len(rate), 14 * 2 * 3)
        self.assertAlmostEqual(float(rate["Pangasinan", "2024-01", "all_items"]["inflation_pct"]), -5)
        self.assertEqual(rate["Pangasinan", "2024-02", "all_items"]["inflation_pct"], "")
        self.assertEqual(qa["Pangasinan", "2023-02", "all_items"]["status"], "missing_both")
        self.assertEqual(qa["Pangasinan", "2024-02", "all_items"]["status"], "missing_prior")

    def test_blank_and_absent_categories_and_unavailable_location(self):
        p, prior, now = "Baguio City", "2024-12", "2025-12"
        # Blank prior transport and absent current housing are equally unknown.
        rows = records(p, prior, 100, 100, "", 100) + records(p, now, 102, 115, 99, 95)[:-1]
        self.analyze(rows, start=now, end=now)
        rates, qa = self.read("inflation.csv"), self.read("coverage.csv")
        self.assertEqual(len(rates), 6)
        self.assertEqual(float(rates[p, now, "all_items"]["inflation_pct"]), 2)
        for basket in ("baseline", "food_heavy"):
            self.assertEqual(rates[p, now, basket]["inflation_pct"], "")
            self.assertEqual(qa[p, now, basket]["missing_current"], "housing")
            self.assertEqual(qa[p, now, basket]["missing_prior"], "transport")
        self.assertEqual(qa["Pangasinan", now, "all_items"]["status"], "missing_both")
        self.assertEqual(qa["Pangasinan", now, "food_heavy"]["missing_current"], "food|transport|housing")

    def test_missing_headline_does_not_block_complete_basket_or_cross_locations(self):
        prev, now = "2021-03", "2022-03"
        rows = (records("Baguio City", prev, 100, 125, 125, 125) +
                records("Baguio City", now, "", 125, 125, 125) +
                records("Pangasinan", prev, 80, 110, 110, 110) +
                records("Pangasinan", now, 100, 121, 121, 121))
        self.analyze(rows, start=now)
        rate, qa = self.read("inflation.csv"), self.read("coverage.csv")
        self.assertEqual(qa["Baguio City", now, "all_items"]["status"], "missing_current")
        self.assertEqual(float(rate["Baguio City", now, "baseline"]["inflation_pct"]), 0)
        self.assertEqual(float(rate["Pangasinan", now, "all_items"]["inflation_pct"]), 25)
        self.assertEqual(float(rate["Pangasinan", now, "food_heavy"]["inflation_pct"]), 10)

    def test_rejects_duplicate_invalid_month_unknown_key_and_nonpositive_nonfinite_cpi(self):
        a = ("Baguio City", "2022-09", "food", 100)
        invalid = [[a, a], [(a[0], "2022-13", *a[2:])], [(a[0], a[1], "other", a[3])],
                   [("elsewhere", *a[1:])]] + [[(*a[:3], x)] for x in [0, -1, "NaN", "inf", "25?"]]
        for rows in invalid:
            with self.subTest(rows=rows):
                self.fixture(rows)
                with self.assertRaises(ValueError):
                    run_analysis(self.source, self.out)
                self.assertFalse(self.out.exists(), "validation must precede output")

    def test_cli_entrypoint_and_deterministic_rebuild(self):
        rows = records("Pangasinan", "2022-06", 123, 101, 103, 120)
        self.fixture(rows)
        args = [sys.executable, str(ROOT / "run_analysis.py"), "--input", str(self.source),
                "--output-dir", str(self.out)]
        result = subprocess.run(args, cwd=self.root, check=True, capture_output=True, text=True)
        self.assertIn("0/6 year-over-year", result.stdout)
        expected = {name: (self.out / name).read_bytes() for name in ("inflation.csv", "coverage.csv")}
        self.analyze(reversed(rows))
        self.assertEqual({n: (self.out / n).read_bytes() for n in expected}, expected)


if __name__ == "__main__":
    unittest.main()
