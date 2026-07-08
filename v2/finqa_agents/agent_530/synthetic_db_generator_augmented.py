import argparse
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer, more fragmented SQLite schema that stores a variety of
share-based-compensation valuation metrics.  The core data required to answer
our question (grant-date fair value per share of RSUs for 2013-2015) is still
present but now lives inside a more generic multi-instrument table together
with plenty of distractors.

Schema overview
===============
1. instruments
   id   INTEGER  PRIMARY KEY
   name TEXT      -- e.g. "RSU – grant-date fair value per share"

2. instrument_year_values
   instrument_id INTEGER  REFERENCES instruments(id)
   year          INTEGER
   metric        TEXT      -- e.g. "grant_fair_value_per_share"
   value         REAL
   PRIMARY KEY (instrument_id, year, metric)

3. year_metadata   (pure noise / distraction)
   year  INTEGER PRIMARY KEY
   cpi   REAL          -- Consumer-price index (fake)
   gdp   REAL          -- GDP growth  (fake)

The answer can be derived by:
  • selecting the instrument_id whose name contains the keyword "RSU – grant-date fair value per share";
  • pulling the "grant_fair_value_per_share" metric for 2013 and 2014;
  • computing the percentage growth.
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TARGET_INSTRUMENT_NAME = "RSU – grant-date fair value per share"
TARGET_METRIC          = "grant_fair_value_per_share"
TARGET_DATA = {
    2013: 40.13,
    2014: 45.45,
    2015: 62.10,
}

DECOY_INSTRUMENTS = [
    "Employee Stock Options – Black-Scholes fair value",
    "Deferred Stock Units – present value",
    "Phantom Shares – liability value",
    "Performance Share Units – lattice valuation",
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_schema(cursor):
    """Create tables if they do not already exist."""
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS instruments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS instrument_year_values (
            instrument_id INTEGER,
            year          INTEGER,
            metric        TEXT,
            value         REAL,
            PRIMARY KEY (instrument_id, year, metric),
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );

        CREATE TABLE IF NOT EXISTS year_metadata (
            year INTEGER PRIMARY KEY,
            cpi  REAL,
            gdp  REAL
        );
        """
    )


def seed_year_metadata(cursor, years):
    rnd = random.Random(42)
    for yr in years:
        cpi = rnd.uniform(100.0, 250.0)
        gdp = rnd.uniform(-2.0, 5.0)
        cursor.execute(
            "INSERT OR REPLACE INTO year_metadata (year, cpi, gdp) VALUES (?, ?, ?);",
            (yr, round(cpi, 2), round(gdp, 2)),
        )


def insert_instrument(cursor, name) -> int:
    cursor.execute("INSERT OR IGNORE INTO instruments (name) VALUES (?);", (name,))
    cursor.execute("SELECT id FROM instruments WHERE name = ?;", (name,))
    return cursor.fetchone()[0]


def seed_decoy_data(cursor):
    rnd = random.Random(123)
    years = list(range(2011, 2017))
    for inst_name in DECOY_INSTRUMENTS:
        inst_id = insert_instrument(cursor, inst_name)
        for yr in years:
            # create a few random metrics for each decoy instrument
            for metric in ("grant_fair_value_per_share", "expected_volatility", "risk_free_rate"):
                val = rnd.uniform(10, 100) if metric == "grant_fair_value_per_share" else rnd.uniform(0.1, 50)
                cursor.execute(
                    "INSERT OR REPLACE INTO instrument_year_values (instrument_id, year, metric, value) VALUES (?, ?, ?, ?);",
                    (inst_id, yr, metric, round(val, 4)),
                )


# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1) Schema
    build_schema(cur)

    # 2) Clean out any existing rows so regeneration is idempotent
    cur.execute("DELETE FROM instrument_year_values;")
    cur.execute("DELETE FROM instruments;")
    cur.execute("DELETE FROM year_metadata;")

    # 3) Insert the target instrument & data
    target_id = insert_instrument(cur, TARGET_INSTRUMENT_NAME)
    for yr, val in TARGET_DATA.items():
        cur.execute(
            "INSERT INTO instrument_year_values (instrument_id, year, metric, value) VALUES (?, ?, ?, ?);",
            (target_id, yr, TARGET_METRIC, val),
        )

    # 4) Insert decoys (other instruments / random data)
    seed_decoy_data(cur)

    # 5) Insert background year-level metadata (noise)
    seed_year_metadata(cur, range(2010, 2021))

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with distractors.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be written")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
