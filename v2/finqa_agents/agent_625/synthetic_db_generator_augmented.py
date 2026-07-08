import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the minimal version produced by
synthetic_db_generator.py.  The goal is to introduce indirection (via foreign
keys) and noise (irrelevant tables / rows) so that an agent has to chain
several hops to obtain the figures required for the question:

    "For the available-for-sale securities, what is the unrealised gain or
    loss at 31-Mar-2005?"

Schema (SQLite – foreign-keys enforced):
    CREATE TABLE categories (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT UNIQUE NOT NULL      -- e.g. "available-for-sale"
    );

    CREATE TABLE balance_sheet_dates (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        bs_date     TEXT UNIQUE NOT NULL  -- ISO date YYYY-MM-DD
    );

    -- Core finance numbers – only these are strictly needed.
    CREATE TABLE securities_data (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id     INTEGER NOT NULL,
        date_id         INTEGER NOT NULL,
        cost            INTEGER NOT NULL,   -- integer dollars (no cents)
        market_value    INTEGER NOT NULL,
        FOREIGN KEY (category_id)  REFERENCES categories(id),
        FOREIGN KEY (date_id)      REFERENCES balance_sheet_dates(id)
    );

    -- Irrelevant distraction: FX rates (never queried by the correct plan).
    CREATE TABLE fx_rates (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        currency    TEXT NOT NULL,
        rate_to_usd REAL NOT NULL,
        as_of       TEXT NOT NULL          -- ISO date
    );

The *available-for-sale* row for 2005-03-31 has cost == market_value (4,218,000)
so the unrealised gain/loss is 0 – consistent with the narrative that "cost
approximates market value".
"""

###############################################################################
# Hard-coded synthetic data                                                   #
###############################################################################

CATEGORY_NAMES: List[str] = [
    "available-for-sale",
    "held-to-maturity",
    "equity-method",
    "trading",
    "derivatives",
]

BALANCE_SHEET_DATES: List[str] = [
    "2004-03-31",
    "2005-03-31",  # <- the date of interest
    "2006-03-31",
    # Extra quarter-end dates (noise)
    "2005-06-30",
    "2005-09-30",
]

# (category, date)  -> (cost, market_value)
SECURITIES_VALUES: Dict[Tuple[str, str], Tuple[int, int]] = {
    # ----- Relevant rows ----------------------------------------------------
    ("available-for-sale", "2005-03-31"): (4_218_000, 4_218_000),
    ("available-for-sale", "2006-03-31"): (6_102_000, 6_102_000),

    # ----- Other categories / noise ----------------------------------------
    ("held-to-maturity",  "2005-03-31"): (29_669_000, 29_570_000),
    ("held-to-maturity",  "2006-03-31"): (16_901_000, 16_866_000),
    ("equity-method",     "2004-03-31"): (1_250_000, 1_400_000),
    ("trading",           "2005-06-30"): (5_000_000, 5_250_000),
    ("derivatives",       "2005-09-30"): (750_000,   700_000),
}

# Dummy FX rates (completely irrelevant to the task; pure distraction)
FX_RATES: List[Tuple[str, float, str]] = [
    ("EUR", 1.05, "2005-03-31"),
    ("JPY", 0.0091, "2005-03-31"),
    ("GBP", 1.85, "2005-03-31"),
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS balance_sheet_dates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            bs_date     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS securities_data (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            date_id         INTEGER NOT NULL,
            cost            INTEGER NOT NULL,
            market_value    INTEGER NOT NULL,
            FOREIGN KEY (category_id)  REFERENCES categories(id),
            FOREIGN KEY (date_id)      REFERENCES balance_sheet_dates(id)
        );

        CREATE TABLE IF NOT EXISTS fx_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            currency    TEXT NOT NULL,
            rate_to_usd REAL NOT NULL,
            as_of       TEXT NOT NULL
        );
        """
    )
    conn.commit()


def _populate_lookup_tables(conn: sqlite3.Connection) -> Tuple[Dict[str, int], Dict[str, int]]:
    """Insert rows in *categories* and *balance_sheet_dates*; return mappings
    name -> id and date_str -> id for convenience when populating the fact
    table."""
    cur = conn.cursor()

    # Categories
    cur.executemany("INSERT OR IGNORE INTO categories (name) VALUES (?);", [(n,) for n in CATEGORY_NAMES])
    cur.execute("SELECT id, name FROM categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # Dates
    cur.executemany(
        "INSERT OR IGNORE INTO balance_sheet_dates (bs_date) VALUES (?);",
        [(d,) for d in BALANCE_SHEET_DATES],
    )
    cur.execute("SELECT id, bs_date FROM balance_sheet_dates;")
    date_map = {d: did for did, d in cur.fetchall()}

    conn.commit()
    return cat_map, date_map


def _populate_securities(conn: sqlite3.Connection, cat_map: Dict[str, int], date_map: Dict[str, int]) -> None:
    rows = [
        (cat_map[cat], date_map[dt], cost, mkt)
        for (cat, dt), (cost, mkt) in SECURITIES_VALUES.items()
    ]
    conn.executemany(
        """INSERT INTO securities_data (category_id, date_id, cost, market_value)
               VALUES (?, ?, ?, ?);""",
        rows,
    )
    conn.commit()


def _populate_fx_rates(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT INTO fx_rates (currency, rate_to_usd, as_of) VALUES (?, ?, ?);",
        FX_RATES,
    )
    conn.commit()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with sqlite3.connect(db_path) as conn:
        _create_schema(conn)
        cat_map, date_map = _populate_lookup_tables(conn)
        _populate_securities(conn, cat_map, date_map)
        _populate_fx_rates(conn)

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
