"""Draw November's two CPI rounding ranges from the released fraction CSV."""
import csv
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "outputs" / "basket-precision.csv"
OUTPUT = ROOT / "outputs" / "november-rounding.svg"
BASKETS = {"baseline": (F("0.4"), F("0.35")),
           "food_heavy": (F("0.5"), F("0.25"))}
LEFT, RIGHT = F("-0.7"), F("0.4")


def endpoints(rows):
    found = {}
    for r in rows:
        if r["month"] != "2026-11":
            continue
        name = r["basket"]
        if name not in BASKETS or name in found:
            raise ValueError(f"Unexpected or duplicate November basket: {name}")
        food, housing = BASKETS[name]
        if (tuple(F(r[k]) for k in ("food_weight", "transport_weight", "housing_weight"))
                != (food, F(1, 4), housing)
                or F(r["half_width_index_points"]) != F(1, 20)
                or r["rule"] != "independent-closed-cpi-box"):
            raise ValueError(f"November basket or precision rule changed: {name}")
        lo, hi = F(r["lower_gap_pp"]), F(r["upper_gap_pp"])
        if not LEFT <= lo <= hi <= RIGHT:
            raise ValueError("Bounds out of order or outside the chart domain")
        found[name] = lo, hi
    if set(found) != BASKETS.keys():
        raise ValueError("Missing November basket")
    return found


def coord(v):
    # Nearest 0.001 SVG unit, keeping exact fractions through the transform.
    n = round((20 + 380 * (v - LEFT) / (RIGHT - LEFT)) * 1000)
    return f"{n // 1000}.{n % 1000:03d}"


def gap(v):
    n = round(abs(v) * 100_000)
    sign = "−" if v < 0 else "+" if v > 0 else ""
    return f"{sign}{n // 100_000}.{n % 100_000:05d}"


def svg(rows):
    bounds = endpoints(rows)
    desc = []
    tracks = []
    for i, name in enumerate(BASKETS):
        lo, hi = bounds[name]
        weight = str(int(100 * BASKETS[name][0])) + "% food"
        result = ("Baguio City higher" if lo > 0 else "Pangasinan higher" if hi < 0
                  else "Equal rates" if lo == hi == 0 else "No strict ranking")
        y = 110 + i * 82
        a, b = coord(lo), coord(hi)
        desc.append(f"{weight}: {gap(lo)} to {gap(hi)} percentage points.")
        tracks.append(f"""  <g id="{name}">
    <text x="20" y="{y-18}" font-size="18" font-weight="bold">{weight}</text>
    <text x="124" y="{y-18}" font-size="15">{result}</text>
    <path d="M20 {y}H400" stroke="#c9cfd0"/>
    <line class="range" x1="{a}" x2="{b}" y1="{y}" y2="{y}" stroke="#165c68" stroke-width="5"/>
    <path d="M{a} {y-7}v14 M{b} {y-7}v14" stroke="#165c68" stroke-width="2.5"/>
    <g paint-order="stroke" stroke="#fff" stroke-width="4" stroke-linejoin="round"><text x="{a}" y="{y+24}" text-anchor="middle" class="lower">{gap(lo)}</text>
    <text x="{b}" y="{y+24}" text-anchor="{'end' if hi > F(1, 3) else 'middle'}" class="upper">{gap(hi)}</text></g>
  </g>""")
    ticks = []
    for val, label in ((F("-0.6"), "−0.6"), (F("-0.3"), "−0.3"), (F(0), "0 (tie)"),
                       (F("0.3"), "+0.3")):
        x = coord(val)
        ticks.append(f'  <path d="M{x} 236v5" stroke="#666"/>'
                     f'<text x="{x}" y="259" text-anchor="middle">{label}</text>')
    zero = coord(F(0))
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="504" height="330" '
        'viewBox="0 0 420 275" role="img" aria-labelledby="title desc">',
        '  <title id="title">November 2026: two food budgets on opposite sides of a tie</title>',
        '  <desc id="desc">Baguio City minus Pangasinan. ' + " ".join(desc)
        + ' Transport stays at 25%. Each CPI level can vary independently by 0.05 index points either way.</desc>',
        '  <rect width="420" height="275" fill="#fff"/>',
        '  <g fill="#192b2e" font-family="Arial, Helvetica, sans-serif" font-size="15">',
        '  <text x="20" y="30" font-size="21" font-weight="bold">Inflation gap, November 2026</text>',
        '  <text x="20" y="53">Baguio City minus Pangasinan, percentage points</text>',
        f'  <line id="zero" x1="{zero}" x2="{zero}" y1="75" y2="236" stroke="#606a6c" stroke-width="1.5"/>',
        *tracks, '  <path d="M20 236H400" stroke="#666"/>', *ticks,
        '  </g>', '</svg>', '',
    ])


def build():
    with SOURCE.open(newline="", encoding="utf-8") as fh:
        return svg(csv.DictReader(fh))


if __name__ == "__main__":
    OUTPUT.write_bytes(build().encode("utf-8"))
