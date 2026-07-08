import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator (basic version)
--------------------------------------
This script creates a minimal SQLite database that captures the data needed to
answer the question:
    "total percentage rents approximated what in thousands for the years ended
     december 31 , 2002 and 2001?"

Schema (v1):
    percentage_rents
        - year INTEGER PRIMARY KEY
        - amount_thousands INTEGER  -- dollar-amount already expressed in thousands

The rows inserted correspond to the three values mentioned in the scenario
narrative.  Extra years/rows will be added later in the *augmented* version of
this generator; for now we only create what is strictly necessary.
"""

DEFAULT_DB_NAME = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS percentage_rents (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    # Values extracted from the scenario narrative (already in thousands)
    data = [
        (2003, 3662000),
        (2002, 1832000),
        (2001, 2157000),
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO percentage_rents (year, amount_thousands) VALUES (?, ?)",
        data,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Connect & build DB
    with sqlite3.connect(args.output) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
