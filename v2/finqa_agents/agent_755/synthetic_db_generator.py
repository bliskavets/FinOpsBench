import sqlite3
import argparse
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script builds a tiny SQLite database containing the minimum amount of
information required to answer the question:

    "How many restricted stocks grants were made in the three-year period?"

The database will consist of a single table:

    restricted_stock_grants
        year            INTEGER PRIMARY KEY  -- fiscal year of the grant batch
        shares_granted  INTEGER             -- number of restricted shares granted in that year

For the purposes of this initial (non-augmented) environment we only add the
three rows that are strictly necessary – one for each of the years 2011, 2012
and 2013.  The numbers come from the markdown table embedded in the scenario
(description provided to the human creating this environment):

    2013 → 192 563  shares
    2012 →  92 729  shares
    2011 → 185 333  shares

The total of those three figures is 470 625, which is the correct answer.

The script accepts a single CLI argument:
    --output <path>   Path where the SQLite database will be written.
                      If the file already exists it will be overwritten.
If the argument is omitted the default path "synthetic_finance.db" is used.
"""

def build_database(db_path: Path):
    # Remove pre-existing file to ensure idempotency
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the only required table
    cur.execute(
        """
        CREATE TABLE restricted_stock_grants (
            year            INTEGER PRIMARY KEY,
            shares_granted  INTEGER NOT NULL
        );
        """
    )

    # Insert the three necessary rows
    grants_data = [
        (2013, 192_563),
        (2012,  92_729),
        (2011, 185_333),
    ]
    cur.executemany(
        "INSERT INTO restricted_stock_grants (year, shares_granted) VALUES (?, ?);",
        grants_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
