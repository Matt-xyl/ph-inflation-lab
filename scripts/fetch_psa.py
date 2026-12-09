"""Fetch this project's frozen 2018=100 CPI window from the public PSA OpenSTAT API."""
from __future__ import annotations

import argparse
import csv
import io
import json
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests  # Only required to refresh the source data.

API = ("https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/"
       "2M/PI/CPI/2018NEW/0012M4ACP22.px")
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "cpi.csv"
LOCATION = {"....City of Baguio": "Baguio City", "....Pangasinan": "Pangasinan"}
GROUP = {"0 - ALL ITEMS": "all_items", "01 - FOOD AND NON-ALCOHOLIC BEVERAGES": "food",
         "04 - HOUSING, WATER, ELECTRICITY, GAS, AND OTHER FUELS": "housing",
         "07 - TRANSPORT": "transport"}
MONTH = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), range(1, 13)))
FIRST = (2018, 1)
LAST = (2026, 11)


def get_json(body=None):
    result = (requests.get(API, timeout=45) if body is None
              else requests.post(API, json=body, timeout=45))
    result.raise_for_status()
    return json.loads(result.content)  # Handles the UTF-8 BOM in PX-Web JSON.


def fetch():
    meta = get_json()
    if "All Income Households by Commodity Group (2018=100)" not in meta["title"]:
        raise ValueError("Table family or base year changed; review before using.")
    fields = {v["code"]: dict(zip(v["valueTexts"], v["values"])) for v in meta["variables"]}
    selections = {"Geolocation": LOCATION, "Commodity Description": GROUP,
                  "Year": {str(y): y for y in range(FIRST[0], LAST[0] + 1)}, "Period": MONTH}
    # Select by labels, not fragile integer IDs; annual average ("Ave") is not a month.
    decode = {dim: {fields[dim][label]: value for label, value in mapping.items()}
              for dim, mapping in selections.items()}
    query = [{"code": dim, "selection": {"filter": "item", "values": list(ids)}}
             for dim, ids in decode.items()]
    cube = get_json({"query": query, "response": {"format": "json"}})
    order = [col["code"] for col in cube["columns"] if col["type"] != "c"]
    if set(order) != set(selections) or len(order) != len(selections):
        raise ValueError(f"Unexpected cube dimensions: {order}")
    rows = {}
    for cell in cube["data"]:
        dims = {dim: decode[dim][code] for dim, code in zip(order, cell["key"], strict=True)}
        year, month = dims["Year"], dims["Period"]
        if not FIRST <= (year, month) <= LAST:
            continue
        key = (dims["Geolocation"], f"{year:04}-{month:02}", dims["Commodity Description"])
        if key in rows:
            raise ValueError(f"Duplicate CPI observation: {key}")
        raw, = cell["values"]
        if raw in {"", ".", "..", "...", "-"}:
            raise ValueError(f"Missing CPI for {key}; refusing to fill gaps.")
        value = Decimal(raw)
        if not value.is_finite() or value <= 0:
            raise ValueError(f"Invalid CPI for {key}: {raw}")
        # Drop only redundant database decimal places, never round away source precision.
        neat = format(value, "f")
        if "." in neat:
            neat = neat.rstrip("0").rstrip(".")
        rows[key] = neat if "." in neat else neat + ".0"

    expected = {(place, f"{y:04}-{m:02}", group)
                for y in range(FIRST[0], LAST[0] + 1) for m in range(1, 13)
                if FIRST <= (y, m) <= LAST for place in LOCATION.values() for group in GROUP.values()}
    if set(rows) != expected:
        raise ValueError(f"Incomplete cube: {len(expected - rows.keys())} expected cells missing.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="Path to the normalized CSV; defaults to data/cpi.csv.")
    args = parser.parse_args()
    rows = fetch()
    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(("location", "month", "category", "cpi"))
    writer.writerows([*key, rows[key]] for key in sorted(rows))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Only replace an existing snapshot after the complete response has been checked.
    with NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
        tmp.write(data.getvalue().encode("utf-8"))
    Path(tmp.name).replace(args.output)
    print(f"Wrote {len(rows)} monthly observations to {args.output}")


if __name__ == "__main__":
    main()
