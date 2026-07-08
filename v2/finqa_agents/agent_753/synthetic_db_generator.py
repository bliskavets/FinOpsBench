import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains exactly the financial facts
needed to answer the question:

    "How many outstanding shares received dividends in 2013 (in millions)?"

The logic (see initial_solution.py) requires two pieces of information:
  1. Total cash dividends actually *paid* in fiscal-year 2015 – used as the
     latest figure explicitly stated in the narrative ($487 million).
  2. The schedule of per-share dividends *declared* in fiscal-year 2013 –
     three quarterly dividends of $0.10 and one quarterly dividend of $0.09
     per share.

From these two data sources one can derive:

    outstanding shares ≈ total_dividends_paid_2015 / total_dividend_per_share_2013

The database therefore holds two tables:

  dividends_paid
  --------------
  • fiscal_year          INTEGER PRIMARY KEY
  • total_paid_million   REAL      -- USD millions

  dividend_declarations
  ---------------------
  • fiscal_year          INTEGER
  • quarter              INTEGER    -- 1 .. 4 (inclusive)
  • dividend_per_share   REAL       -- USD per share

Both tables are fully populated for years that appear in the narrative, but
nothing more.
"""

# -----------------------------------------------------------------------------
# Helper: (re)create the tables
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Drop existing tables, if they exist (idempotent behaviour)
    cur.execute("DROP TABLE IF EXISTS dividends_paid;")
    cur.execute("DROP TABLE IF EXISTS dividend_declarations;")

    cur.execute(
        """
        CREATE TABLE dividends_paid (
            fiscal_year INTEGER PRIMARY KEY,
            total_paid_million REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_declarations (
            fiscal_year INTEGER,
            quarter INTEGER,
            dividend_per_share REAL,
            PRIMARY KEY (fiscal_year, quarter)
        );
        """
    )
    conn.commit()

# -----------------------------------------------------------------------------
# Populate with the figures extracted from the scenario text
# -----------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Table: dividends_paid (amounts in USD millions)
    cur.executemany(
        "INSERT INTO dividends_paid (fiscal_year, total_paid_million) VALUES (?, ?);",
        [
            (2015, 487.0),
            (2014, 485.0),
            (2013, 456.0),
        ],
    )

    # Table: dividend_declarations (USD per share)
    declarations_2013 = [
        (2013, 1, 0.10),
        (2013, 2, 0.10),
        (2013, 3, 0.10),
        (2013, 4, 0.09),
    ]

    declarations_2014 = [
        (2014, 1, 0.10),
        (2014, 2, 0.10),
        (2014, 3, 0.10),
        (2014, 4, 0.10),
    ]

    declarations_2015 = [
        (2015, 1, 0.10),
        (2015, 2, 0.10),
        (2015, 3, 0.10),
        (2015, 4, 0.10),
    ]

    cur.executemany(
        "INSERT INTO dividend_declarations (fiscal_year, quarter, dividend_per_share) VALUES (?, ?, ?);",
        declarations_2013 + declarations_2014 + declarations_2015,
    )

    conn.commit()

# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB holding dividend information."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start from a clean slate

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic finance DB successfully created at: {db_path}")


if __name__ == "__main__":
    main()
