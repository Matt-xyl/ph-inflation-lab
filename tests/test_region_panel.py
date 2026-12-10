import json
import unittest
from decimal import Decimal as D, ROUND_HALF_UP
from region_panel import compare, read_panel, rate, DATA, META, MONTH_RANGE, REGIONS
import hashlib

class RegionTests(unittest.TestCase):
    def test_published_region_bulletins(self):
        raw=read_panel()
        expected={"CAR":"7.6","Ilocos":"7.3"}
        for region, published in expected.items():
            now, prior=(raw[region,m] for m in ("2026-04","2025-04"))
            self.assertEqual(((now-prior)*100/prior).quantize(D(".1"),rounding=ROUND_HALF_UP),D(published))
    def test_missing_not_zero_and_checksums(self):
        self.assertIsNone(rate(D(110),None))
        self.assertIsNone(rate(None,D(100)))
        self.assertEqual(hashlib.sha256(DATA.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                         json.loads(META.read_text())["sha256"])
    def test_panel_and_local_series_are_distinct(self):
        rows=compare()
        self.assertEqual(len(read_panel()),len(MONTH_RANGE)*2)
        self.assertEqual(len(rows),95)
        self.assertEqual(sum((a>c and b<d) or (a<c and b>d) for _,a,b,c,d in rows),17)
        m,a,b,c,d=next(x for x in rows if x[0]=="2026-04")
        self.assertEqual(b.quantize(D(".1")),D("7.4"))
        self.assertNotEqual(a,b)
