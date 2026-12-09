"""Release checks independent of the SQLite implementation."""
import csv
import math
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parent
def rows(file):
    with (root / file).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))

def require(condition, message):
    if not condition:
        raise ValueError(message)

places = ("Baguio City", "Pangasinan")
weights = {"baseline": (.4, .25, .35), "food_heavy": (.5, .25, .25)}
categories = ("food", "transport", "housing")
inputs = rows("data/cpi.csv")
actuals = rows("outputs/inflation.csv")
cpi = {(r["location"], r["month"], r["category"]): float(r["cpi"]) for r in inputs}
yoy = {(r["location"], r["month"], r["series"]): r["inflation_pct"] for r in actuals}
months = sorted({r["month"] for r in inputs})
require(len(inputs) == len(cpi), "Duplicate input values")
require(len(actuals) == len(yoy), "Duplicate result values")
require(len(yoy) == 6 * len(months), "Unexpected number of output rows")

def index(place, month, series):
    if series == "all_items":
        return cpi[place, month, series]
    return math.fsum(weight * cpi[place, month, cat]
                     for weight, cat in zip(weights[series], categories))

checked = 0
for place in places:
    for month in months:
        prior = f"{int(month[:4])-1:04d}{month[4:]}"
        for series in ("all_items", *weights):
            result = yoy[place, month, series]
            try:
                expected = 100 * (index(place, month, series) / index(place, prior, series) - 1)
            except KeyError:
                require(not result, f"Missing data silently filled: {place} {month} {series}")
                continue
            require(result and abs(float(result) - expected) < 0.00001,
                    f"Failed independent CPI check: {place} {month} {series}")
            checked += 1

april = yoy["Baguio City", "2026-04", "all_items"]
require(f"{float(april):.1f}" == "7.4", "April 2026 not reconciled to official 7.4%")

for name in ("headline.svg", "basket-gap.svg"):
    path = root / "outputs" / name
    require(ET.parse(path).getroot().tag == "{http://www.w3.org/2000/svg}svg", f"Invalid {name}")
    require(path.stat().st_size > 1000, f"Unexpectedly small {name}")

ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
with zipfile.ZipFile(root / "outputs" / "baguio-yoy-check.xlsx") as book:
    require(book.testzip() is None, "Workbook ZIP check failed")
    sheets = [ET.fromstring(book.read(name)) for name in book.namelist()
              if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")]
    require(sheets, "Workbook has no worksheets")
    require(any(s.findall(".//m:f", ns) for s in sheets), "Workbook contains no formula")
    require(not any(s.findall(".//m:c[@t='e']", ns) for s in sheets), "Workbook contains cached errors")
print(f"Verified {checked} calculated rates independently, official 7.4% benchmark, two SVGs, and XLSX package.")
