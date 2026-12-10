"""Exact basket-gap arithmetic for the included positive CPI levels."""
import csv
from fractions import Fraction as F
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "cpi.csv"
GROUPS = ("food", "transport", "housing")
PLACES = ("Baguio City", "Pangasinan")


def read_levels(path=DATA):
    values = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["location"], row["month"], row["category"]
            if key in values:
                raise ValueError(f"duplicate observation: {key}")
            v = F(row["cpi"])
            if v <= 0:
                raise ValueError(f"nonpositive CPI: {key}")
            values[key] = v
    return values


def paired_levels(values, month):
    year, period = month.split("-")
    prior = f"{int(year)-1:04}-{period}"
    return tuple(tuple(values[place, m, group] for group in GROUPS)
                 for place in PLACES for m in (month, prior))


def basket_gap(levels, weights):
    """Percentage points, Baguio's year-on-year rate minus Pangasinan's."""
    if len(weights) != 3 or any(w < 0 for w in weights) or sum(weights) != 1:
        raise ValueError("three nonnegative weights must sum exactly to one")
    sums = [sum(x*w for x, w in zip(row, weights, strict=True)) for row in levels]
    a, b, c, d = sums
    if min(b, d) <= 0:
        raise ValueError("prior index must be positive")
    return 100 * (a/b - c/d)


def november():
    levels = paired_levels(read_levels(), "2026-11")
    for food in map(F, ("0.4", "0.429768", "0.429769", "0.5")):
        diff = basket_gap(levels, (food, F(1,4), 1-food-F(1,4)))
        print(f"{float(food*100):8.4f}% food  {float(diff):+.8f} pp")


if __name__ == "__main__":
    november()
