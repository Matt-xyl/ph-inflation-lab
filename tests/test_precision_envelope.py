"""Independent corner enumeration and public-snapshot checks, using only the standard library."""
import csv
import itertools
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import precision_envelope as p
from basket_case import basket_gap

ROOT = Path(__file__).resolve().parents[1]
UNIFORM = (F(1, 3),) * 3
BASE = ((10, 20, 30), (10, 10, 10), (30, 25, 20), (20, 10, 15))


def corners(levels, weights, h):
    # Directly evaluate each perturbed set of cells. No interval formulas from the solver.
    active = [(r, c) for r in range(4) for c in range(3) if weights[c]]
    low = high = None
    for signs in itertools.product((-1, 1), repeat=len(active)):
        cells = [list(row) for row in levels]
        for (r, c), sign in zip(active, signs):
            cells[r][c] += sign*h
        a, b, c, d = [sum(v*w for v, w in zip(row, weights)) for row in cells]
        diff = 100*((a-b)/b - (c-d)/d)
        low = diff if low is None else min(low, diff)
        high = diff if high is None else max(high, diff)
    return low, high


class Precision(unittest.TestCase):
    def test_all_4096_independent_corners(self):
        h = F(1, 20)
        x = p.precision_box(BASE, UNIFORM, h)
        self.assertEqual((x.low, x.high), corners(BASE, UNIFORM, h))

    def test_zero_weight_sweep(self):
        for weights in [(1, 0, 0), (0, F(1, 3), F(2, 3)), (F(1, 4), 0, F(3, 4))]:
            with self.subTest(weights=weights):
                x = p.precision_box(BASE, weights, F(1, 2))
                self.assertEqual((x.low, x.high), corners(BASE, weights, F(1, 2)))

    def test_zero_width_existing_exact_formula_and_tie(self):
        x = p.precision_box(BASE, UNIFORM, 0)
        self.assertEqual(x.low, basket_gap(BASE, UNIFORM))
        self.assertEqual((x.center, x.high), (x.low, x.low))
        same = p.precision_box([[100, 100, 100]]*4, UNIFORM, 0)
        self.assertEqual(same.ranking, "tie throughout")

    def test_city_swap_reverses_endpoints(self):
        y = p.precision_box(BASE[2:] + BASE[:2], UNIFORM)
        x = p.precision_box(BASE, UNIFORM)
        self.assertEqual((x.center, x.low, x.high), (-y.center, -y.high, -y.low))

    def test_wider_box_cannot_narrow(self):
        a = p.precision_box(BASE, UNIFORM, F(1, 10))
        b = p.precision_box(BASE, UNIFORM, F(1, 2))
        self.assertLess(b.low, a.low)
        self.assertLess(a.high, b.high)
        self.assertTrue(a.low < a.center < a.high)

    def test_zero_at_either_bound_is_not_a_strict_order(self):
        # At h=1 the least Baguio ratio and greatest Pangasinan ratio are both 1.
        rows = [[12]*3, [10]*3, [8]*3, [10]*3]
        e = p.precision_box(rows, UNIFORM, 1)
        self.assertEqual(e.low, 0)
        self.assertGreater(e.high, 0)
        self.assertEqual(e.ranking, "not strictly identified")
        reverse = p.precision_box(rows[2:] + rows[:2], UNIFORM, 1)
        self.assertEqual(reverse.high, 0)
        self.assertEqual(reverse.ranking, "not strictly identified")

    def test_missing_active_and_zero_weight_fields(self):
        rows = [list(row) for row in BASE]
        rows[0][0] = None
        rows[2][0] = ""
        self.assertIsNone(p.precision_box(rows, UNIFORM))
        self.assertEqual(p.precision_box(rows, (0, 1, 0)), p.precision_box(BASE, (0, 1, 0)))

    def test_bad_inputs(self):
        for weights, h in [((-1, 1, 1), 0), ((1, 1, 1), 1), ((1, 0), 0),
                           ((0.5, 0.5, 0), 0), (UNIFORM, -1), (UNIFORM, 10)]:
            with self.subTest(weights=weights, h=h), self.assertRaises(ValueError):
                p.precision_box(BASE, weights, h)
        with self.assertRaises(ValueError):
            p.precision_box(BASE[:3], UNIFORM)
        with self.assertRaises(ValueError):
            p.precision_box([(), (), (), ()], UNIFORM)

    def test_same_published_levels_do_not_force_a_tie(self):
        x = p.precision_box([[100]*3]*4, UNIFORM)
        self.assertEqual(x.center, 0)
        self.assertTrue(x.low < 0 < x.high)

    def test_snapshot_and_november_sensitive_slice(self):
        values = p.read_levels()
        data = list(p.results(values, p.months(), p.BASKETS))
        self.assertEqual(len(data), 190)
        self.assertEqual(len({(m, n) for m, n, _, _ in data}), 190)
        self.assertTrue(all(x.low <= x.center <= x.high for _, _, _, x in data))
        nov = p.read_month(values, "2026-11")
        for f in (F("0.429768"), F("0.429769")):
            self.assertEqual(p.precision_box(nov, (f, F("0.25"), F("0.75")-f)).ranking,
                             "not strictly identified")
        self.assertGreater(basket_gap(nov, (F("0.429768"), F(".25"), F(".320232"))), 0)
        self.assertLess(basket_gap(nov, (F("0.429769"), F(".25"), F(".320231"))), 0)

    def test_missing_csv_row_is_explicit(self):
        values = p.read_levels()
        del values[("Baguio City", "2025-11", "housing")]
        rows = list(p.results(values, ("2026-11",), p.BASKETS))
        self.assertTrue(all(x is None for _, _, _, x in rows))
        payload = list(csv.DictReader(p.csv_bytes(rows).decode().splitlines()))
        self.assertTrue(all(r["ranking"] == "missing" and r["lower_gap_pp"] == "" for r in payload))

    def test_month_range_and_precision_are_explicit(self):
        self.assertEqual(len(p.months()), 95)
        for bad in ("2026-12", "2018-11", "2026-2"):
            with self.assertRaises(ValueError):
                p.read_month({}, bad)

    def test_command_outputs_exact_csv_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "new.csv"
            def cli(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "precision_envelope.py"), *args],
                                      capture_output=True, text=True, check=False)
            args = ("--month", "2026-11", "--weights", "1/2", "0.25", "0.25", "--write-new", str(path))
            r = cli(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
            saved = path.read_bytes()
            rec = list(csv.DictReader(saved.decode().splitlines()))
            self.assertEqual(len(rec), 1)
            self.assertLess(F(rec[0]["upper_gap_pp"]), 0)
            self.assertIn("percentage points", r.stdout)
            self.assertNotEqual(cli(*args).returncode, 0)
            self.assertEqual(path.read_bytes(), saved)
            self.assertNotEqual(cli("--verify-release", "--weights", "1", "0", "0").returncode, 0)
            self.assertNotEqual(cli("--half-width", "-1").returncode, 0)

    def test_standard_release_check_and_tampered_files(self):
        raw = p.csv_bytes(p.results(p.read_levels(), p.months(), p.BASKETS))
        p.verify_release(raw)
        with tempfile.TemporaryDirectory() as d:
            other = Path(d) / "altered.csv"
            other.write_bytes(b"truncated\n")
            with self.assertRaisesRegex(ValueError, "release CSV"):
                p.verify_release(raw, asset=other)
            with self.assertRaisesRegex(ValueError, "source bytes"):
                p.verify_release(raw, source=other)

    def test_csv_reader_preserves_blank_and_refuses_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "small.csv"
            header = "location,month,category,cpi\n"
            blank = "Baguio City,2026-11,food,\n"
            file.write_text(header+blank, encoding="utf-8")
            self.assertIsNone(p.read_levels(file)["Baguio City", "2026-11", "food"])
            file.write_text(header+blank+blank, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                p.read_levels(file)
            file.write_text(header+"Baguio City,2026-11,food\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "malformed"):
                p.read_levels(file)

    def test_snapshot_switch_count_certificates(self):
        values = p.read_levels()
        nominal, certified = [], []
        for m in p.months():
            levels = p.read_month(values, m)
            a, b = [p.precision_box(levels, w) for w in p.BASKETS.values()]
            if a.center*b.center < 0:
                nominal.append(m)
                if a.low > 0 > b.high or a.high < 0 < b.low:
                    certified.append(m)
        self.assertEqual(len(nominal), 10)
        self.assertEqual(certified, ["2022-03", "2022-06", "2023-01", "2023-02", "2026-11"])
