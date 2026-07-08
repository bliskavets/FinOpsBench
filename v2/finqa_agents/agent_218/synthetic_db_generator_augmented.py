import argparse
import sqlite3
import os
from random import uniform, randint, choice

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer SQLite data-set than the minimal version used in the
straight-line solution.  The goal is to introduce more schema objects,
non-relevant rows and a different storage unit (prices stored in CENTS)
so that the agent is forced to take several hops (id lookup –> raw value
retrieval –> unit conversion –> maths) in order to reach the answer.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master list of benchmarks (WTI, Brent, Henry Hub, etc.)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL     -- crude, gas, index, etc.
        );
        """
    )

    # Yearly average prices are now stored in CENTS to force a unit
    # conversion step later on.  Composite PK guarantees uniqueness.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_prices (
            benchmark_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            price_cents INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            PRIMARY KEY (benchmark_id, year),
            FOREIGN KEY (benchmark_id) REFERENCES benchmarks(id)
        );
        """
    )

    # Completely irrelevant, noisy table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regional_indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            year INTEGER NOT NULL,
            demand_index REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_benchmarks(conn: sqlite3.Connection):
    cur = conn.cursor()

    benchmarks = [
        ("wti crude oil", "crude"),
        ("brent crude oil", "crude"),
        ("henry hub natural gas", "gas"),
        ("dubai fateh", "crude"),
        ("lng east asia", "gas"),
    ]

    cur.executemany("INSERT OR IGNORE INTO benchmarks(name, category) VALUES(?, ?);", benchmarks)
    conn.commit()


def populate_prices(conn: sqlite3.Connection):
    """Insert the real task data plus a fair amount of noise."""
    cur = conn.cursor()
    # Helper to fetch benchmark_id quickly
    def bid(name: str):
        (b_id,) = cur.execute("SELECT id FROM benchmarks WHERE name = ?;", (name,)).fetchone()
        return b_id

    # TRUE data for WTI (stored in CENTS)
    true_rows = [
        (bid("wti crude oil"), 2010, int(round(79.61 * 100))),
        (bid("wti crude oil"), 2011, int(round(95.11 * 100))),
        (bid("wti crude oil"), 2012, int(round(94.15 * 100))),
    ]

    # A bunch of synthetic noise for other benchmarks / years (also cents)
    noise_rows = []
    for name in ["brent crude oil", "henry hub natural gas", "dubai fateh"]:
        b_id = bid(name)
        for yr in range(2008, 2014):
            # Skip years that coincide with true data just for neatness
            if name == "brent crude oil" and yr in (2010, 2011, 2012):
                continue
            price_cents = int(round(uniform(30.0, 140.0) * 100))
            noise_rows.append((b_id, yr, price_cents))

    cur.executemany(
        """
        INSERT OR IGNORE INTO yearly_prices(benchmark_id, year, price_cents)
        VALUES (?, ?, ?);
        """,
        true_rows + noise_rows,
    )
    conn.commit()


def populate_regional_indices(conn: sqlite3.Connection):
    cur = conn.cursor()
    regions = ["NAM", "EMEA", "LATAM", "APAC"]
    for yr in range(2005, 2015):
        for r in regions:
            cur.execute(
                "INSERT INTO regional_indices(region, year, demand_index) VALUES(?, ?, ?);",
                (r, yr, round(uniform(50.0, 150.0), 2)),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="SQLite DB output file path"
    )
    args = parser.parse_args()

    # Ensure directory exists and recreate DB from scratch each time
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_benchmarks(conn)
        populate_prices(conn)
        populate_regional_indices(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()