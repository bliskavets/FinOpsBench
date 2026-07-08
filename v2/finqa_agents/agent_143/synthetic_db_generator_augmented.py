import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** version of the synthetic-database generator builds a richer
schema and fills it with additional (mostly irrelevant) data so that the path
from the question to the correct answer is longer and less obvious to an
agent.

Schema (v2)
===========
1. areas
       area_id      INTEGER PRIMARY KEY
       name         TEXT UNIQUE            -- e.g. "united states onshore"
       region       TEXT                   -- high-level classifier (US, CA, INTL…)

2. products
       product_code TEXT PRIMARY KEY       -- e.g. "oil", "gas", "ngl"
       description  TEXT

3. production_forecast
       forecast_id  INTEGER PRIMARY KEY AUTOINCREMENT
       area_id      INTEGER  REFERENCES areas(area_id)
       year         INTEGER
       product_code TEXT     REFERENCES products(product_code)
       volume       REAL     -- expressed in mmbbl for oil; other units ignored

4. reserve_snapshots
       snapshot_id  INTEGER PRIMARY KEY
       as_of_date   TEXT                  -- ISO date
       notes        TEXT

5. reserve_percentages
       snapshot_id  INTEGER  REFERENCES reserve_snapshots(snapshot_id)
       reserve_type TEXT                   -- "proved", "probable", etc.
       percentage   REAL                   -- 0–100
       PRIMARY KEY (snapshot_id, reserve_type)

The design allows for multiple years, multiple products and multiple reserve
snapshots so that naïve strategies that e.g. just “take the first row” are
likely to fail.

Rows critical to the answer:
  • oil production volumes for the four geographic areas (total 60 mmbbl).
  • reserve_percentages where as_of_date = "2004-12-31" AND reserve_type = "proved" (95%).
Everything else is distracting noise.
"""

# ---------------------------------------------------------------------------
# Data to be inserted
# ---------------------------------------------------------------------------

AREAS: List[Tuple[int, str, str]] = [
    (1, "united states onshore", "US"),
    (2, "united states offshore", "US"),
    (3, "canada", "CA"),
    (4, "international", "INTL"),
    # Decoy / noise areas
    (5, "exploratory basin alpha", "INTL"),
]

PRODUCTS: List[Tuple[str, str]] = [
    ("oil", "Crude oil and condensates"),
    ("gas", "Natural gas"),
    ("ngl", "Natural gas liquids"),
]

# (area_id, year, product_code, volume)
# Oil – the ONLY numbers that matter for the final answer
_PRODUCTION_OIL = [
    (1, 2005, "oil", 12.0),
    (2, 2005, "oil", 10.0),
    (3, 2005, "oil", 12.0),
    (4, 2005, "oil", 26.0),
]

# Gas and NGL – pure distraction
_PRODUCTION_NOISE: List[Tuple[int, int, str, float]] = [
    (1, 2005, "gas", 250.0),
    (2, 2005, "gas", 180.0),
    (3, 2005, "ngl", 30.0),
    (5, 2006, "oil", 5.0),   # different year & irrelevant area
]

PRODUCTION_FORECAST = _PRODUCTION_OIL + _PRODUCTION_NOISE

RESERVE_SNAPSHOTS: List[Tuple[int, str, str]] = [
    (1, "2004-12-31", "Year-end 2004 snapshot"),
    # Additional historical snapshot to confuse the agent
    (2, "2003-12-31", "Year-end 2003 snapshot"),
]

# (snapshot_id, reserve_type, percentage)
RESERVE_PERCENTAGES: List[Tuple[int, str, float]] = [
    # Critical row – proved = 95% at 2004-12-31
    (1, "proved", 95.0),
    # Noise rows
    (1, "probable", 3.0),
    (1, "possible", 2.0),
    (2, "proved", 92.0),
    (2, "probable", 5.0),
    (2, "possible", 3.0),
]


# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def create_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(db_path))


def drop_tables(cur: sqlite3.Cursor):
    cur.execute("DROP TABLE IF EXISTS reserve_percentages;")
    cur.execute("DROP TABLE IF EXISTS reserve_snapshots;")
    cur.execute("DROP TABLE IF EXISTS production_forecast;")
    cur.execute("DROP TABLE IF EXISTS products;")
    cur.execute("DROP TABLE IF EXISTS areas;")


def create_tables(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE areas(
            area_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            region TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE products(
            product_code TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE production_forecast(
            forecast_id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            product_code TEXT NOT NULL,
            volume REAL NOT NULL,
            FOREIGN KEY(area_id) REFERENCES areas(area_id),
            FOREIGN KEY(product_code) REFERENCES products(product_code)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reserve_snapshots(
            snapshot_id INTEGER PRIMARY KEY,
            as_of_date TEXT NOT NULL,
            notes TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reserve_percentages(
            snapshot_id INTEGER NOT NULL,
            reserve_type TEXT NOT NULL,
            percentage REAL NOT NULL,
            PRIMARY KEY (snapshot_id, reserve_type),
            FOREIGN KEY(snapshot_id) REFERENCES reserve_snapshots(snapshot_id)
        );
        """
    )


def insert_rows(cur: sqlite3.Cursor):
    cur.executemany("INSERT INTO areas(area_id, name, region) VALUES (?,?,?);", AREAS)
    cur.executemany("INSERT INTO products(product_code, description) VALUES (?,?);", PRODUCTS)
    cur.executemany(
        "INSERT INTO production_forecast(area_id, year, product_code, volume) VALUES (?,?,?,?);",
        PRODUCTION_FORECAST,
    )
    cur.executemany(
        "INSERT INTO reserve_snapshots(snapshot_id, as_of_date, notes) VALUES (?,?,?);",
        RESERVE_SNAPSHOTS,
    )
    cur.executemany(
        "INSERT INTO reserve_percentages(snapshot_id, reserve_type, percentage) VALUES (?,?,?);",
        RESERVE_PERCENTAGES,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_db(db_path: Path):
    with create_connection(db_path) as conn:
        cur = conn.cursor()
        drop_tables(cur)
        create_tables(cur)
        insert_rows(cur)
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database file that will be (re)created.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
