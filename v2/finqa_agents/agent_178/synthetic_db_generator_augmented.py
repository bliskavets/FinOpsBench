import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# --------------------------------------------------------------------------------------
#  synthetic_db_generator_augmented.py
# --------------------------------------------------------------------------------------
# This generator creates a *richer* SQLite database than the minimal one produced in
# step-2.  The new schema purposefully splits information across several tables so that
# retrieving a cumulative-return figure requires *multiple* joins (entity → id → value
# + date → id).  A handful of irrelevant entities / dates are also injected to increase
# the search space and make naïve strategies more brittle.
#
#  Schema
#  ======
#    entities(
#        id      INTEGER PRIMARY KEY,
#        name    TEXT UNIQUE                     -- canonical, lower-cased
#    )
#
#    dates(
#        id      INTEGER PRIMARY KEY,
#        date    TEXT UNIQUE                     -- "MM/DD/YYYY"
#    )
#
#    cumulative_returns(
#        entity_id  INTEGER  NOT NULL,
#        date_id    INTEGER  NOT NULL,
#        value      REAL     NOT NULL,
#        PRIMARY KEY (entity_id, date_id),
#        FOREIGN KEY (entity_id) REFERENCES entities(id),
#        FOREIGN KEY (date_id)   REFERENCES dates(id)
#    )
#
#    sectors (noise table)
#        entity_id  INTEGER,
#        sector     TEXT
#
# Indexes are added so that look-ups remain efficient despite the larger volume.
# --------------------------------------------------------------------------------------

# Original ground-truth data (UPS + two benchmarks)
truth_dates: List[str] = [
    "12/31/2010",
    "12/31/2011",
    "12/31/2012",
    "12/31/2013",
    "12/31/2014",
    "12/31/2015",
]

ground_truth_values = {
    "united parcel service inc .": [100.00, 103.88, 107.87, 158.07, 171.77, 160.61],
    "standard & poor 2019s 500 index": [100.00, 102.11, 118.43, 156.77, 178.22, 180.67],
    "dow jones transportation average": [100.00, 100.01, 107.49, 151.97, 190.08, 158.23],
}

# Additional noisy entities (completely synthetic)
extra_entities: List[str] = [
    "acme logistics corp",
    "global shipping ltd",
    "quick delivery services",
    "techno transport holdings",
    "oceanic freight company",
    "eastern air cargo",
    "northern rail movers",
    "alpha beta courier",
    "zenith supply chain index",
]

# Helper -------------------------------------------------------------------------------

def random_growth_series(n: int = 6, start: float = 100.0) -> List[float]:
    """Generate a semi-plausible cumulative-return series of length *n*."""
    vals = [start]
    for _ in range(n - 1):
        growth = random.uniform(-0.15, 0.25)  # –15 % to +25 %
        vals.append(round(vals[-1] * (1.0 + growth), 2))
    return vals

# Database population ------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS entities (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS dates (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS cumulative_returns (
            entity_id INTEGER NOT NULL,
            date_id   INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (entity_id, date_id),
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (date_id)   REFERENCES dates(id)
        );

        -- purely decorative table introducing irrelevant information
        CREATE TABLE IF NOT EXISTS sectors (
            entity_id INTEGER,
            sector    TEXT,
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )

    # Helpful indexes
    cur.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name);
        CREATE INDEX IF NOT EXISTS idx_dates_date   ON dates(date);
        CREATE INDEX IF NOT EXISTS idx_cumret_entity_date ON cumulative_returns(entity_id, date_id);
        """
    )
    conn.commit()


def insert_dates(conn: sqlite3.Connection, dates: List[str]):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO dates(date) VALUES (?);", [(d,) for d in dates])
    conn.commit()


def insert_entities(conn: sqlite3.Connection, entities: List[str]):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO entities(name) VALUES (?);", [(e.lower(),) for e in entities])
    conn.commit()


def fetch_id(cur: sqlite3.Cursor, table: str, col: str, value: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE {col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in {table}.{col}")
    return int(row[0])


def populate_cumulative_returns(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Ground-truth records ----------------------------------------------------------
    for entity, series in ground_truth_values.items():
        ent_id = fetch_id(cur, "entities", "name", entity.lower())
        for d, v in zip(truth_dates, series):
            date_id = fetch_id(cur, "dates", "date", d)
            cur.execute(
                "INSERT OR REPLACE INTO cumulative_returns(entity_id, date_id, value) VALUES (?,?,?);",
                (ent_id, date_id, v),
            )

    # 2) Noise records -----------------------------------------------------------------
    for entity in extra_entities:
        ent_id = fetch_id(cur, "entities", "name", entity.lower())
        series = random_growth_series(len(truth_dates))
        for d, v in zip(truth_dates, series):
            date_id = fetch_id(cur, "dates", "date", d)
            cur.execute(
                "INSERT OR REPLACE INTO cumulative_returns(entity_id, date_id, value) VALUES (?,?,?);",
                (ent_id, date_id, v),
            )

    conn.commit()


def populate_sectors(conn: sqlite3.Connection):
    """Insert arbitrary sector data for every entity (serves no purpose for the task)."""
    sectors_pool = [
        "Industrials",
        "Transportation",
        "Technology",
        "Consumer Discretionary",
        "Energy",
    ]
    cur = conn.cursor()
    cur.execute("SELECT id FROM entities;")
    rows = cur.fetchall()
    for (ent_id,) in rows:
        cur.execute(
            "INSERT OR REPLACE INTO sectors(entity_id, sector) VALUES (?, ?);",
            (ent_id, random.choice(sectors_pool)),
        )
    conn.commit()

# Entry-point --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite database to generate (will be overwritten).",
    )
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if out_path.exists():
        out_path.unlink()  # ensure clean build

    conn = sqlite3.connect(out_path)
    try:
        create_schema(conn)
        # Insert canonical list of dates once.
        insert_dates(conn, truth_dates)
        # Gather full entity list.
        all_entities: List[str] = list(ground_truth_values.keys()) + extra_entities
        insert_entities(conn, all_entities)
        # Populate data tables
        populate_cumulative_returns(conn)
        populate_sectors(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic finance database generated at: {out_path.resolve()}")


if __name__ == "__main__":
    main()
