"""Rebuild the official and illustrative year-over-year inflation series."""

import argparse
import csv
import math
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
SQL = ROOT / "sql" / "inflation.sql"
LOCATIONS = {"Baguio City", "Pangasinan"}
CATEGORIES = {"all_items", "food", "transport", "housing"}
INPUT_FIELDS = ("location", "month", "category", "cpi")
INFLATION_FIELDS = ("location", "month", "series", "inflation_pct")
COVERAGE_FIELDS = ("location", "month", "series", "current_index", "prior_year_index",
                   "missing_current", "missing_prior", "status")


def month_value(value):
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) or value.startswith("0000"):
        raise ValueError(f"expected calendar month YYYY-MM, got {value!r}")
    return value


def load_input(db, path):
    db.execute("""CREATE TABLE cpi (
        location TEXT NOT NULL, month TEXT NOT NULL, category TEXT NOT NULL,
        cpi REAL, PRIMARY KEY (location, month, category)
    )""")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        cols = reader.fieldnames or []
        if not set(INPUT_FIELDS).issubset(cols) or len(cols) != len(set(cols)) or "" in cols:
            raise ValueError(f"{path}: expected unique named columns including {INPUT_FIELDS}")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("row length differs from header")
                location, month, category, raw = (row[k].strip() for k in INPUT_FIELDS)
                month_value(month)
                if location not in LOCATIONS or category not in CATEGORIES:
                    raise ValueError(f"unexpected location or category: {location!r}, {category!r}")
                # A blank source value is unknown, not zero. Never fill from neighbors.
                cpi = float(raw) if raw else None
                if cpi is not None and not (math.isfinite(cpi) and cpi > 0):
                    raise ValueError(f"expected a finite positive CPI or blank, got {raw!r}")
                db.execute("INSERT INTO cpi VALUES (?, ?, ?, ?)", (location, month, category, cpi))
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"{path}:{reader.line_num}: duplicate {location}/{month}/{category}") from exc
            except ValueError as exc:
                raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
    first, last = db.execute("SELECT MIN(month), MAX(month) FROM cpi").fetchone()
    if first is None:
        raise ValueError(f"{path}: no observations; refusing to create an empty report")
    return first, last


def write_report(path, fields, rows):
    # Prepare each file before replacing the prior copy; blank numeric cells represent NULL.
    tmp_path = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent,
                                prefix=path.stem + "-", suffix=".tmp", delete=False) as f:
            tmp_path = Path(f.name)
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(fields)
            for row in rows:
                writer.writerow(f"{row[k]:.6f}" if isinstance(row[k], float) else row[k]
                                for k in fields)
        os.replace(tmp_path, path)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()


def run_analysis(input_path, output_dir, start=None, end=None):
    """Calculate with full available history, then limit displayed months if requested."""
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        first, last = load_input(db, Path(input_path))
        start = month_value(start) if start is not None else first
        end = month_value(end) if end is not None else last
        if start > end:
            raise ValueError("report start month is after end month")
        rows = db.execute(SQL.read_text(encoding="utf-8"), {
            "first_month": min(start, first), "last_month": max(end, last),
            "report_start": start, "report_end": end,
        }).fetchall()
    finally:
        db.close()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_report(output_dir / "inflation.csv", INFLATION_FIELDS, rows)
    write_report(output_dir / "coverage.csv", COVERAGE_FIELDS, rows)
    return len(rows), sum(row["status"] == "complete" for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "cpi.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    parser.add_argument("--start", metavar="YYYY-MM", help="first report month; default: first source month")
    parser.add_argument("--end", metavar="YYYY-MM", help="last report month; default: last source month")
    args = parser.parse_args()
    try:
        total, complete = run_analysis(args.input, args.output_dir, args.start, args.end)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f"Analysis failed: {exc}\n")
    print(f"{complete}/{total} year-over-year rates calculable; {total-complete} left blank.")
    print(f"Wrote inflation.csv and coverage.csv in {args.output_dir}")


if __name__ == "__main__":
    main()
