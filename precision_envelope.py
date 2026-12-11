"""Which fixed-basket inflation rankings survive a stated input-precision box?"""
import argparse
import csv
import hashlib
import io
import re
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path

from basket_case import DATA, GROUPS, PLACES

HALF = F(1, 20)  # Index points, not percentage points or a probability.
BASKETS = {
    "baseline": (F(2, 5), F(1, 4), F(7, 20)),
    "food_heavy": (F(1, 2), F(1, 4), F(1, 4)),
}
ASSET = Path(__file__).resolve().parent / "outputs" / "basket-precision.csv"
RULE = "independent-closed-cpi-box"
SOURCE = "Philippine Statistics Authority OpenSTAT table 0012M4ACP22"
VINTAGE = "2026-12-09"
SOURCE_SHA = "e0c4c9f95748b18821c5c68d8034ed5c762204023c2038841d3fc9ce9ca5f1ea"
HEADER = ("month", "basket", "food_weight", "transport_weight", "housing_weight",
          "half_width_index_points", "published_gap_pp", "lower_gap_pp", "upper_gap_pp",
          "ranking", "rule", "source", "source_retrieval_date")


@dataclass(frozen=True)
class Envelope:
    center: F
    low: F
    high: F

    @property
    def ranking(self):
        if self.low > 0:
            return "Baguio higher"
        if self.high < 0:
            return "Pangasinan higher"
        if self.low == self.high == 0:
            return "tie throughout"
        return "not strictly identified"


def rational(value):
    """Accept exact decimal/fraction strings, integers and Fractions; never floats."""
    if type(value) not in (int, F, str):
        raise ValueError("use exact integer, decimal text or fraction text")
    return F(value)


def bounded_number(text):
    # Protect the CLI from huge exponents. All snapshot levels fit in ordinary decimals.
    if len(text) > 48 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+|[0-9]+/[0-9]+)", text):
        raise argparse.ArgumentTypeError("use a short decimal or fraction, such as 0.25 or 1/4")
    try:
        return F(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("invalid fraction") from exc


def check_weights(weights):
    weights = tuple(rational(w) for w in weights)
    if len(weights) != 3 or min(weights) < 0 or sum(weights) != 1:
        raise ValueError("three nonnegative weights in food, transport, housing order must sum to 1")
    return weights


def precision_box(levels, weights, half_width=HALF):
    """Four rows: Baguio current/prior, Pangasinan current/prior. None means missing.

    Independent closed index-level bounds with a common half-width. Endpoints are sharp
    for this box, not necessarily attainable under an agency's undisclosed rounding rule.
    """
    weights = check_weights(weights)
    h = rational(half_width)
    if h < 0:
        raise ValueError("half-width must be nonnegative")
    rows = tuple(tuple(r) for r in levels)
    if len(rows) != 4 or any(len(r) != 3 for r in rows):
        raise ValueError("expected four rows of three CPI levels")
    missing = False
    sums = []
    for row in rows:
        total = F(0)
        for w, raw in zip(weights, row):
            if not w:
                continue  # Irrelevant to this basket, even if absent.
            if raw is None or raw == "":
                missing = True
                continue
            x = rational(raw)
            if x <= h:
                raise ValueError("a positive-weight CPI interval touches or crosses zero")
            total += w*x
        sums.append(total)
    if missing:
        return None
    a, b, c, d = sums
    return Envelope(
        100*(a/b-c/d),
        100*((a-h)/(b+h) - (c+h)/(d-h)),
        100*((a+h)/(b-h) - (c-h)/(d+h)),
    )


def months():
    # Same named historical comparison window as the repository's fixed snapshot.
    return tuple(f"{y:04}-{m:02}" for y in range(2019, 2027) for m in range(1, 13)
                 if (y, m) <= (2026, 11))


def read_levels(path=DATA):
    values = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream)
        if table.fieldnames != ["location", "month", "category", "cpi"]:
            raise ValueError("expected location,month,category,cpi columns")
        for row in table:
            key = (row["location"], row["month"], row["category"])
            if key in values:
                raise ValueError(f"duplicate observation: {key}")
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"malformed row: {key}")
            raw = row["cpi"].strip()
            value = F(raw) if raw else None
            if value is not None and value <= 0:
                raise ValueError(f"nonpositive CPI: {key}")
            values[key] = value
    return values


def verify_release(raw, asset=ASSET, source=DATA):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("source bytes differ from the recorded PSA snapshot")
    if raw != asset.read_bytes():
        raise ValueError("release CSV does not match a fresh exact calculation")


def read_month(values, month):
    if month not in months():
        raise ValueError("choose a month from 2019-01 through 2026-11")
    prior = f"{int(month[:4])-1:04}-{month[5:]}"
    return tuple(tuple(values.get((place, t, g)) for g in GROUPS)
                 for place in PLACES for t in (month, prior))


def results(values, periods, baskets, half_width=HALF):
    for month in periods:
        levels = read_month(values, month)
        for name, weights in baskets.items():
            yield month, name, weights, precision_box(levels, weights, half_width)


def csv_bytes(records, half_width=HALF):
    stream = io.StringIO(newline="")
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(HEADER)
    for month, name, weights, result in records:
        tail = ("", "", "", "missing") if result is None else (
            result.center, result.low, result.high, result.ranking)
        w.writerow((month, name, *weights, half_width, *tail, RULE, SOURCE, VINTAGE))
    return stream.getvalue().encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    pick = parser.add_mutually_exclusive_group()
    pick.add_argument("--month", help="one month in the historical window (default: 2026-11)")
    pick.add_argument("--all", action="store_true", help="summarize each basket across the 95 months")
    pick.add_argument("--verify-release", action="store_true", help="rebuild the standard exact CSV in memory and check its bytes")
    parser.add_argument("--weights", nargs=3, type=bounded_number, metavar=("FOOD", "TRANSPORT", "HOUSING"),
                        help="custom basket as fractions adding to one")
    parser.add_argument("--half-width", type=bounded_number, default=None, help="index points either side of a published level (default 0.05)")
    parser.add_argument("--write-new", type=Path, metavar="CSV", help="also write a new file, refusing to overwrite")
    args = parser.parse_args(argv)
    if args.verify_release and (args.weights or args.half_width is not None or args.write_new):
        parser.error("--verify-release is for the untouched standard snapshot and baskets")
    try:
        h = HALF if args.half_width is None else args.half_width
        baskets = BASKETS if args.weights is None else {"custom": check_weights(args.weights)}
        periods = months() if args.all or args.verify_release else (args.month or "2026-11",)
        rows = list(results(read_levels(DATA), periods, baskets, h))
        raw = csv_bytes(rows, h)
        if args.verify_release:
            verify_release(raw)
            print(f"Verified {len(rows)} rows against {ASSET.name}.")
            return
        if args.write_new:
            with args.write_new.open("xb") as f:
                f.write(raw)
        print(f"Conditional on independent closed +/-{h} index-point bounds; gaps in percentage points.")
        if args.all:
            for name in baskets:
                counts = Counter(r.ranking if r else "missing" for _, n, _, r in rows if n == name)
                print(name + ": " + "; ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
            if args.weights is None:
                by_month = {m: {} for m in periods}
                for m, name, _, r in rows:
                    by_month[m][name] = r
                switches = [(m, pair["baseline"], pair["food_heavy"]) for m, pair in by_month.items()
                            if all(pair.values()) and pair["baseline"].center*pair["food_heavy"].center < 0]
                certified = [m for m, a, b in switches if a.low > 0 > b.high or a.high < 0 < b.low]
                print(f"Opposite published rankings: {len(switches)}; strict opposite signs throughout "
                      f"the assumed box: {len(certified)}.")
                print("Certified months: " + (", ".join(certified) or "none"))
        else:
            for month, name, _, r in rows:
                if r is None:
                    print(month, name, "missing")
                else:
                    print(f"{month} {name}: published {float(r.center):+.5f}; bounds "
                          f"[{float(r.low):+.5f}, {float(r.high):+.5f}]; {r.ranking}.")
            print("Shown to five decimals. Exact rational bounds determine the verdict and appear in the CSV.")
    except (OSError, ValueError, ZeroDivisionError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
