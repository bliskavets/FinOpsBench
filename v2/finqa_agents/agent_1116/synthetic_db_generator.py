import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator.py

Creates a minimal SQLite database that holds just enough information to
compute Union Pacific’s freight‐revenue-per-route-mile metric for the year
2009.  Two small tables are created:

1. RouteMiles(year INTEGER PRIMARY KEY, miles INTEGER)
2. FreightRevenues(year INTEGER PRIMARY KEY, revenue_millions INTEGER)

Only the data points required for the task are inserted (year 2009), but the
schema leaves room for additional years should they be added later.
"""

def build_database(db_path: Path) -> None:
    # Connect (SQLite will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS RouteMiles (
            year   INTEGER PRIMARY KEY,
            miles  INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS FreightRevenues (
            year             INTEGER PRIMARY KEY,
            revenue_millions INTEGER NOT NULL  -- stored in millions of USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate with the figures extracted from the scenario
    # ------------------------------------------------------------------
    route_miles_2009 = 32094          # from scenario narrative
    freight_rev_2009 = 13373          # from markdown table (millions of USD)

    cur.execute(
        "INSERT OR REPLACE INTO RouteMiles(year, miles) VALUES (?, ?);",
        (2009, route_miles_2009),
    )
    cur.execute(
        "INSERT OR REPLACE INTO FreightRevenues(year, revenue_millions) VALUES (?, ?);",
        (2009, freight_rev_2009),
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Union Pacific scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    build_database(db_path)


if __name__ == "__main__":
    main()
