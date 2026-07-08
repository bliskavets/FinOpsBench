import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* synthetic SQLite database that models a small
energy–commodity domain.  Additional tables and noisy records are introduced so
that agentic systems have to navigate multiple hops and filter out irrelevant
information when answering questions such as

    "What are the natural-gas prices as a percentage of WTI oil prices in 2017?"

Schema (high-level):

1.  commodities
        id          INTEGER  primary key
        name        TEXT     unique (e.g., "WTI_OIL")
        symbol      TEXT     shorthand ticker (e.g., "CL")
        category    TEXT     (e.g., "CRUDE_OIL", "GAS", "RENEWABLE")

2.  price_sources
        id          INTEGER  primary key
        source_name TEXT     unique
        reliability REAL     between 0 and 1 (higher is better)

3.  commodity_prices (annual averages)
        id              INTEGER primary key
        commodity_id    INTEGER  (FK → commodities.id)
        year            INTEGER  (4-digit)
        price_source_id INTEGER  (FK → price_sources.id)
        unit            TEXT     (e.g., "$ /bbl", "$ /mmbtu")
        price_value     REAL

4.  daily_prices  (NOT NEEDED for the current question, acts as noise)
        id              INTEGER primary key
        commodity_id    INTEGER
        price_source_id INTEGER
        date            TEXT     (ISO yyyy-mm-dd)
        price_value     REAL

Only tables 1-3 are *useful* for the current task; table 4 is present to
increase the search space.  Within the data, multiple price sources exist; the
most reliable one (EIA_SPOT) is intended to be used by the correct plan, while
other sources as well as unrelated commodities/years add further distraction.
"""

# ---------------------------------------------------------------------------
# Static synthetic data
# ---------------------------------------------------------------------------

COMMODITIES: List[Tuple[int, str, str, str]] = [
    (1, "WTI_OIL", "CL", "CRUDE_OIL"),
    (2, "BRENT_OIL", "BRN", "CRUDE_OIL"),
    (3, "NATURAL_GAS", "NG", "GAS"),
    (4, "COAL", "COAL", "SOLID_FUEL"),
    (5, "SOLAR_INDEX", "SOLAR", "RENEWABLE"),
]

PRICE_SOURCES: List[Tuple[int, str, float]] = [
    (1, "EIA_SPOT", 0.95),      # intended authoritative source
    (2, "REUTERS", 0.85),
    (3, "BLOOMBERG", 0.90),
]

# Annual average prices for the authoritative source (id=1)
CORE_PRICE_DATA: List[Tuple[int, int, int, str, float]] = [
    # commodity_id, year, price_source_id, unit, price_value
    (1, 2015, 1, "$ /bbl", 48.66),
    (1, 2016, 1, "$ /bbl", 43.29),
    (1, 2017, 1, "$ /bbl", 50.80),

    (3, 2015, 1, "$ /mmbtu", 2.62),
    (3, 2016, 1, "$ /mmbtu", 2.52),
    (3, 2017, 1, "$ /mmbtu", 2.99),

    # Extra: Brent – not required for the target answer
    (2, 2015, 1, "$ /bbl", 52.32),
    (2, 2016, 1, "$ /bbl", 43.64),
    (2, 2017, 1, "$ /bbl", 54.12),
]

# Additional noisy price rows from less-reliable sources
NOISY_PRICE_DATA: List[Tuple[int, int, int, str, float]] = [
    (1, 2017, 2, "$ /bbl", 51.05),     # WTI from Reuters
    (3, 2017, 2, "$ /mmbtu", 3.02),     # Gas from Reuters
    (1, 2017, 3, "$ /bbl", 50.70),     # WTI from Bloomberg
    (3, 2017, 3, "$ /mmbtu", 2.97),     # Gas from Bloomberg

    # Irrelevant years
    (1, 2018, 1, "$ /bbl", 64.90),
    (3, 2018, 1, "$ /mmbtu", 3.15),
]

# Daily prices for noise only (a very small sample)
DAILY_PRICES: List[Tuple[int, int, str, str, float]] = [
    # commodity_id, price_source_id, date, unit, price_value
    (1, 1, "2017-06-15", "$ /bbl", 44.46),
    (3, 1, "2017-06-15", "$ /mmbtu", 2.89),
    (2, 1, "2017-06-15", "$ /bbl", 47.02),
]


# ---------------------------------------------------------------------------
# Helper to build DB
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables to keep the generator idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS daily_prices;
        DROP TABLE IF EXISTS commodity_prices;
        DROP TABLE IF EXISTS commodities;
        DROP TABLE IF EXISTS price_sources;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE commodities (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            symbol TEXT,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE price_sources (
            id INTEGER PRIMARY KEY,
            source_name TEXT UNIQUE NOT NULL,
            reliability REAL DEFAULT 0.5
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE commodity_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            price_source_id INTEGER NOT NULL,
            unit TEXT NOT NULL,
            price_value REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id),
            FOREIGN KEY (price_source_id) REFERENCES price_sources(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE daily_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id INTEGER NOT NULL,
            price_source_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            unit TEXT NOT NULL,
            price_value REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id),
            FOREIGN KEY (price_source_id) REFERENCES price_sources(id)
        );
        """
    )

    # Populate tables
    cur.executemany(
        "INSERT INTO commodities (id, name, symbol, category) VALUES (?, ?, ?, ?);",
        COMMODITIES,
    )

    cur.executemany(
        "INSERT INTO price_sources (id, source_name, reliability) VALUES (?, ?, ?);",
        PRICE_SOURCES,
    )

    cur.executemany(
        """
        INSERT INTO commodity_prices (commodity_id, year, price_source_id, unit, price_value)
        VALUES (?, ?, ?, ?, ?);
        """,
        CORE_PRICE_DATA + NOISY_PRICE_DATA,
    )

    cur.executemany(
        """
        INSERT INTO daily_prices (commodity_id, price_source_id, date, unit, price_value)
        VALUES (?, ?, ?, ?, ?);
        """,
        DAILY_PRICES,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple tables and distractor data."\
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_augmented_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()