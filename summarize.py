"""Independent portfolio summary from the verified pipeline output."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / "outputs" / "inflation.csv").open(newline="", encoding="utf-8-sig") as handle:
    values = {
        (row["location"], row["month"], row["series"]): float(row["inflation_pct"])
        for row in csv.DictReader(handle)
        if row["inflation_pct"].strip()
    }
months = sorted({month for _, month, _ in values})
places = ("Baguio City", "Pangasinan")

def gap(month, series):
    left, right = (values.get((place, month, series)) for place in places)
    return None if left is None or right is None else left - right

def sign(value):
    return (value > 1e-8) - (value < -1e-8)

official = [(m, value) for m in months if (value := gap(m, "all_items")) is not None]
both = [(m, x, y) for m in months if (x := gap(m, "baseline")) is not None
        and (y := gap(m, "food_heavy")) is not None]
if not official or not both:
    raise SystemExit("No comparable official and/or modeled months.")
reversals = [(m, x, y) for m, x, y in both if sign(x) * sign(y) == -1]
n_baguio = sum(sign(value) > 0 for _, value in official)
n_pangasinan = sum(sign(value) < 0 for _, value in official)
m, _ = official[-1]
a, b = (values[(place, m, "all_items")] for place in places)
print(f"Headline coverage: {official[0][0]} through {m} ({len(official)} paired months)")
print(f"Higher headline YoY: Baguio {n_baguio}; Pangasinan {n_pangasinan}; "
      f"ties {len(official)-n_baguio-n_pangasinan}")
print(f"Most recent paired month {m}: Baguio {a:.2f}%, Pangasinan {b:.2f}%")
print(f"Basket rank reversals: {len(reversals)} of {len(both)} paired months")
for month, base, food in reversals:
    print(f"  {month}: baseline gap {base:+.4f} pp; food-heavy gap {food:+.4f} pp")
if not reversals:
    month, base, food = min(both, key=lambda item: min(abs(item[1]), abs(item[2])))
    print(f"  Closest to a tie: {month}; gaps {base:+.4f}, {food:+.4f} pp")
