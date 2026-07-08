import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This file creates an *augmented* version of the synthetic finance database.  
The schema is deliberately more elaborate than in the minimal version in order to
force multi-hop reasoning when answering questions.

Schema overview
---------------
1. segments (id, name, category)
2. metrics  (id, name)
3. units    (name PRIMARY KEY, multiplier_to_millions REAL)
4. financial_results (segment_id, metric_id, year, value, unit)  — all values
   must be converted via `units.multiplier_to_millions` to obtain a figure in
   millions of USD.

For the Institutional Client Services (ICS) segment, the *Pre-Tax Earnings* for
2013 and 2014 are stored **in thousands of USD**, whereas most other rows use
millions.  Consequently, any consumer of the DB has to:  
segment name ➔ id ➔ metric name ➔ id ➔ retrieve (value, unit) ➔ convert the
value to millions by looking up the multiplier in `units`.

The numbers for ICS are taken from the original table so that the true answer
("10%" change) remains intact after conversion.
"""

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # segments catalogue
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );
        """
    )

    # metrics catalogue
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # measurement units and their multiplier to convert a raw value into
    # *millions* of USD (which is the canonical unit we will answer in)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS units (
            name TEXT PRIMARY KEY,
            multiplier_to_millions REAL NOT NULL
        );
        """
    )

    # fact table with the actual numbers
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_results (
            segment_id INTEGER NOT NULL REFERENCES segments(id),
            metric_id  INTEGER NOT NULL REFERENCES metrics(id),
            year       INTEGER NOT NULL,
            value      REAL    NOT NULL,
            unit       TEXT    NOT NULL REFERENCES units(name),
            PRIMARY KEY (segment_id, metric_id, year)
        );
        """
    )

    conn.commit()


def seed_catalogues(conn: sqlite3.Connection) -> Tuple[dict, dict]:
    """Insert catalogue data and return helper mappings (name -> id)."""
    segments = [
        ("Institutional Client Services", "Markets"),
        ("Investment Banking", "Banking"),
        ("Asset Management", "Investments"),
        ("Global Markets", "Markets"),
        ("Consumer & Wealth Management", "Wealth"),
    ]
    metrics = [
        "Pre-Tax Earnings",
        "Total Net Revenues",
        "Operating Expenses",
        "Headcount",
        "Profit Margin",
    ]
    units = [
        ("millions_usd", 1.0),
        ("thousands_usd", 0.001),
        ("billions_usd", 1000.0),
        ("millions_eur", 1.1),   # pretend EUR→USD ≈ 1.1 at the time
    ]

    cur = conn.cursor()

    # segments
    cur.executemany("INSERT OR IGNORE INTO segments (name, category) VALUES (?, ?);", segments)

    # metrics
    cur.executemany("INSERT OR IGNORE INTO metrics (name) VALUES (?);", [(m,) for m in metrics])

    # units
    cur.executemany(
        "INSERT OR IGNORE INTO units (name, multiplier_to_millions) VALUES (?, ?);",
        units,
    )
    conn.commit()

    # Build mappings
    seg_map = {row[1]: row[0] for row in conn.execute("SELECT id, name FROM segments;")}
    met_map = {row[1]: row[0] for row in conn.execute("SELECT id, name FROM metrics;")}
    return seg_map, met_map


def seed_financials(conn: sqlite3.Connection, seg_map: dict, met_map: dict) -> None:
    """Populate the financial_results fact table with both relevant and distractor data."""
    rows: List[Tuple[int, int, int, float, str]] = []

    ############################################################################
    # Relevant rows – the *only* ones ultimately needed for our target question.
    ############################################################################
    ics_id = seg_map["Institutional Client Services"]
    pre_tax_id = met_map["Pre-Tax Earnings"]

    # Store them in *thousands* of USD to require unit conversion.
    rows += [
        (ics_id, pre_tax_id, 2012, 5_634_000, "thousands_usd"),  # 5,634 millions
        (ics_id, pre_tax_id, 2013, 3_929_000, "thousands_usd"),  # 3,929 millions
        (ics_id, pre_tax_id, 2014, 4_317_000, "thousands_usd"),  # 4,317 millions
    ]

    ############################################################################
    # Plausible but irrelevant distractor data to increase complexity
    ############################################################################
    import random

    other_segments = [
        s for s in seg_map.values() if s != ics_id
    ]
    other_metrics = [
        met_map[m] for m in met_map if m != "Pre-Tax Earnings"
    ]

    for seg_id in other_segments:
        for met_id in other_metrics:
            for yr in (2012, 2013, 2014, 2015):
                unit_choice = random.choice(["millions_usd", "thousands_usd", "billions_usd", "millions_eur"])
                if unit_choice == "millions_usd":
                    base = random.uniform(1000, 20000)
                elif unit_choice == "thousands_usd":
                    base = random.uniform(1000, 20000) * 1000  # store as thousands
                elif unit_choice == "billions_usd":
                    base = random.uniform(1, 20)  # billions
                else:  # millions_eur
                    base = random.uniform(1000, 20000)
                rows.append((seg_id, met_id, yr, round(base, 2), unit_choice))

    # Insert everything
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_results
              (segment_id, metric_id, year, value, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start from a clean slate

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        seg_map, met_map = seed_catalogues(conn)
        seed_financials(conn, seg_map, met_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
