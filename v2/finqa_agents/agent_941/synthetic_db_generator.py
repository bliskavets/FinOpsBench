import argparse
import os
import sqlite3
from pathlib import Path

"""
Synthetic DB generator for the PCA corrugated-products scenario.

The minimal information required to answer the target question is the
corrugated-products volume (in billion square feet) for 2003 and 2004.
We still add an extra, irrelevant year (2002) to make the table look
slightly more realistic so later tasks can build more complexity on top
of it if needed.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop the table if it exists so we always start fresh when the
    # generator is re-run.
    cur.execute("DROP TABLE IF EXISTS corrugated_products_volume")
    cur.execute(
        """
        CREATE TABLE corrugated_products_volume (
            year INTEGER PRIMARY KEY,
            volume_bsf REAL            -- volume sold, billion square feet
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        (2002, 26.0),  # extra row – not needed for the answer but useful noise
        (2003, 28.1),
        (2004, 29.9),
    ]
    conn.executemany(
        "INSERT INTO corrugated_products_volume(year, volume_bsf) VALUES(?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to write the generated SQLite DB to.",
    )
    args = parser.parse_args()

    # Ensure the target directory exists.
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB so we start clean.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
