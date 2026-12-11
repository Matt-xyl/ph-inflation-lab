"""Check the published visual against the fraction CSV and its own axis."""
import csv
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction

import plot_november as p

NS = {"s": "http://www.w3.org/2000/svg"}


class NovemberChart(unittest.TestCase):
    def setUp(self):
        with p.SOURCE.open(encoding="utf-8", newline="") as f:
            self.rows = [r for r in csv.DictReader(f) if r["month"] == "2026-11"]
        self.root = ET.fromstring(p.build())

    def test_committed_bytes_match_release_inputs(self):
        self.assertEqual(p.OUTPUT.read_bytes(), p.build().encode("utf-8"))

    def test_endpoints_and_labels(self):
        known = {
            "baseline": ("8681000/220755951", "242391000/662281613",
                         "+0.03932", "+0.36599"),
            "food_heavy": ("-17231400/27357277", "-1692200/5471577",
                           "−0.62987", "−0.30927"),
        }
        tie = self.root.find(".//s:line[@id='zero']", NS)
        self.assertEqual(tie.get("x1"), tie.get("x2"))
        zero = Fraction(tie.get("x1"))
        self.assertLess(abs(zero - Fraction(2880, 11)), Fraction(1, 2000))
        scale = Fraction(3800, 11)  # 380 SVG units span 1.1 percentage points
        for row in self.rows:
            key = row["basket"]
            self.assertEqual((row["lower_gap_pp"], row["upper_gap_pp"]), known[key][:2])
            group = self.root.find(f".//s:g[@id='{key}']", NS)
            bar = group.find("s:line[@class='range']", NS)
            for n, side in enumerate(("lower", "upper")):
                x = Fraction(bar.get(f"x{n + 1}"))
                v = Fraction(row[side + "_gap_pp"])
                self.assertLessEqual(abs(x - (20 + (v + Fraction(7, 10))*scale)),
                                     Fraction(1, 2000))
                self.assertEqual(x > zero, v > 0)
                label = group.find(f".//s:text[@class='{side}']", NS)
                self.assertEqual(Fraction(label.get("x")), x)
                self.assertEqual(label.text, known[key][2 + n])

    def test_accessible_units_date_zero_and_bounds(self):
        self.assertEqual(self.root.get("role"), "img")
        self.assertEqual(self.root.get("aria-labelledby"), "title desc")
        title = self.root.find("s:title[@id='title']", NS).text
        desc = self.root.find("s:desc[@id='desc']", NS).text
        self.assertIn("November 2026", title)
        for term in ("+0.03932", "+0.36599", "−0.62987", "−0.30927",
                     "Baguio City minus Pangasinan", "percentage points", "independently"):
            self.assertIn(term, desc)
        self.assertIn("0 (tie)", list(self.root.itertext()))

    def test_readme_exposes_exact_bounds_without_the_image(self):
        lines = (p.ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        for row in self.rows:
            weight = 100 * Fraction(row["food_weight"])
            text = next(line for line in lines if line.startswith(f"At {weight}% food,"))
            for side in ("lower_gap_pp", "upper_gap_pp"):
                self.assertIn(f"`{row[side]}`", text)
            self.assertIn("percentage points", text)

    def test_no_silent_missing_duplicate_or_wrong_scenario(self):
        edits = (self.rows[:1], self.rows + self.rows[:1],
                 [dict(self.rows[0], transport_weight="3/10"), self.rows[1]],
                 [dict(self.rows[0], half_width_index_points="0"), self.rows[1]],
                 [dict(self.rows[0], upper_gap_pp="999"), self.rows[1]])
        for rows in edits:
            with self.assertRaises(ValueError):
                p.svg(rows)


if __name__ == "__main__":
    unittest.main()
