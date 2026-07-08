import argparse, sqlite3, random, os, datetime, sys

"""
synthetic_db_generator.py
-------------------------
Creates a tiny sqlite data-base that holds exactly the pieces of information
needed to answer the question **and nothing more** (for the non-augmented
version of the environment).

Schema
======
1. accumulated_amortization
   • year   INTEGER  PRIMARY KEY
   • amount_thousands  INTEGER   -- stored in *thousands of dollars*

2. amortization_forecast
   • year    INTEGER  PRIMARY KEY
   • expense_millions REAL       -- stored in *millions of dollars*

Only a handful of rows are inserted – enough to model the figures that
appear in the narrative:
   • 2005 accumulated amortisation : 646,560 (thousands)
   • 2006 forecast expense        : 183.6   (millions)
Some extra «noise» (non-essential years) is also included just so that the
DB does not look completely trivial, yet it is still solvable in a straight
line.
"""

def make_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """CREATE TABLE IF NOT EXISTS accumulated_amortization (
                year INTEGER PRIMARY KEY,
                amount_thousands INTEGER NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS amortization_forecast (
                year INTEGER PRIMARY KEY,
                expense_millions REAL NOT NULL
            );"""
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core facts required for the answer
    cur.execute(
        "INSERT OR REPLACE INTO accumulated_amortization(year, amount_thousands) VALUES (?, ?);",
        (2005, 646_560),
    )

    cur.execute(
        "INSERT OR REPLACE INTO amortization_forecast(year, expense_millions) VALUES (?, ?);",
        (2006, 183.6),
    )

    # A pinch of extra, non-critical data (acts as mild distraction)
    extra_amort = {
        2003: 420_123,
        2004: 517_444,
    }
    for yr, amt in extra_amort.items():
        cur.execute(
            "INSERT OR REPLACE INTO accumulated_amortization(year, amount_thousands) VALUES(?, ?);",
            (yr, amt),
        )

    extra_forecast = {
        2007: 178.3,
        2008: 174.4,
        2009: 172.7,
        2010: 170.3,
    }
    for yr, exp in extra_forecast.items():
        cur.execute(
            "INSERT OR REPLACE INTO amortization_forecast(year, expense_millions) VALUES(?, ?);",
            (yr, exp),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance db")
    parser.add_argument(
        "--output",
        type=str,
        required=True,
        help="Path where synthetic sqlite database will be stored (e.g. synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Remove existing database if present to generate afresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = make_connection(args.output)
    try:
        initialise_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
