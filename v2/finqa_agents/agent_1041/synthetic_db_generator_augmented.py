import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic-database generator
--------------------------------------
Compared with the minimal database produced in *synthetic_db_generator.py*, the
augmented version introduces a richer schema and a larger volume of distracting
information so that the reasoning path for an agent becomes deeper (multiple
joins / filters are now required).

Schema overview
===============
segments              one row per business segment
segment_aliases       alternative names that may appear in reports (noise)
financial_metrics     wide table holding yearly metric values for segments
currency              currency codes & descriptions (irrelevant for the task)

Only the combination:
  segment  = "Home and Networks Mobility"
  metric   = "net_sales"
  years    = 2006, 2007, 2008
contains the values that lead to the correct answer (9 164, 10 014, 10 086).
All other rows are decoys.
"""

def create_database(db_path: Path):
    # ---------------------------------------------------------------------
    # Establish connection (create file if necessary)
    # ---------------------------------------------------------------------
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS segment_aliases (
            alias        TEXT PRIMARY KEY,
            segment_id   INTEGER NOT NULL REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric_id    INTEGER PRIMARY KEY,
            segment_id   INTEGER NOT NULL REFERENCES segments(segment_id),
            year         INTEGER NOT NULL,
            metric       TEXT NOT NULL,           -- e.g. 'net_sales', 'opex'
            value        REAL    NOT NULL,       -- stored in *millions* USD
            unit         TEXT    NOT NULL        -- textual description
        );

        -- Additional noise table (never consulted by the tools)
        CREATE TABLE IF NOT EXISTS currency (
            code         TEXT PRIMARY KEY,
            description  TEXT NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate reference / lookup tables
    # ------------------------------------------------------------------
    segments = [
        (1, "Home and Networks Mobility"),
        (2, "Enterprise Solutions"),
        (3, "Public Safety & Government"),
        (4, "Emerging Technologies")
    ]
    cur.executemany("INSERT OR REPLACE INTO segments VALUES (?, ?);", segments)

    # Aliases – provide additional names to mislead a careless agent
    aliases = [
        ("HN Mobility", 1),
        ("Home Networks", 1),
        ("Enterprise", 2),
        ("ESG", 2),
        ("PSG", 3)
    ]
    cur.executemany("INSERT OR REPLACE INTO segment_aliases VALUES (?, ?);", aliases)

    # Currency table (pure noise)
    cur.executemany(
        "INSERT OR IGNORE INTO currency VALUES (?, ?);",
        [("USD", "United States Dollar"), ("EUR", "Euro"), ("JPY", "Japanese Yen")]
    )

    # ------------------------------------------------------------------
    # 3. Populate financial metrics
    # ------------------------------------------------------------------
    random.seed(42)  # deterministic filler values

    def rand_val(base):
        """Return a random-ish integer around *base* to generate decoys."""
        return int(base * random.uniform(0.7, 1.4))

    rows = []

    # 3.a) True rows for the target metric ------------------------------------------------
    true_values = {
        2006: 9164,
        2007: 10014,
        2008: 10086,
    }
    for yr, val in true_values.items():
        rows.append((None, 1, yr, "net_sales", val, "USD millions"))

    # 3.b) Additional years for the same segment (noise) ----------------------------------
    extra_years = [2005, 2009, 2010]
    bases = [8800, 10350, 10420]
    for yr, base in zip(extra_years, bases):
        rows.append((None, 1, yr, "net_sales", rand_val(base), "USD millions"))
        rows.append((None, 1, yr, "opex", rand_val(base * 0.15), "USD millions"))

    # 3.c) Other metrics & other segments (noise) -----------------------------------------
    for seg_id in (2, 3, 4):
        for yr in range(2005, 2011):
            rows.append((None, seg_id, yr, "net_sales", rand_val(7000 + 500 * seg_id), "USD millions"))
            rows.append((None, seg_id, yr, "operating_earnings", rand_val(600 + 80 * seg_id), "USD millions"))

    cur.executemany(
        "INSERT INTO financial_metrics (metric_id, segment_id, year, metric, value, unit) VALUES (?, ?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
