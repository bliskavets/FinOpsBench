import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains just enough
# information to answer the question:
#   "for the lending segment , in millions , for 2018 , 2017 , and 2016 , what
#    was the largest earnings from equity securities?"
# -----------------------------------------------------------------------------
# Schema
#   segments(id, name)
#   earnings(id, segment_id, year, metric, amount)
# -----------------------------------------------------------------------------
# The data inserted reproduce the relevant figures from the provided table.
# Only the metrics required to compute the answer are included, but the schema
# is generic enough to be easily extended in later, more-complex versions.
# -----------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Enable foreign keys for safety
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS earnings (
            id          INTEGER PRIMARY KEY,
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric      TEXT NOT NULL,
            amount      INTEGER NOT NULL,  -- stored in millions USD
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables
    # ------------------------------------------------------------------
    # Insert the lending segment (the problem statement refers to
    # "investing & lending"; we shorten it to "lending" for convenience)
    cur.execute("INSERT OR IGNORE INTO segments (name) VALUES (?)", ("investing & lending",))
    segment_id = cur.lastrowid if cur.lastrowid != 0 else cur.execute("SELECT id FROM segments WHERE name=?", ("investing & lending",)).fetchone()[0]

    # Helper for inserting one row in earnings table
    def add_earning(year: int, metric: str, amount: int):
        cur.execute(
            "INSERT INTO earnings (segment_id, year, metric, amount) VALUES (?, ?, ?, ?)",
            (segment_id, year, metric, amount),
        )

    # Data for equity securities (figures taken from the original table)
    equity_data = {
        2018: 4455,
        2017: 4578,
        2016: 2573,
    }
    for yr, amt in equity_data.items():
        add_earning(yr, "equity securities", amt)

    # Additional metric to make the schema realistic (not needed for the answer
    # but helps future extension)
    debt_data = {
        2018: 3795,
        2017: 2660,
        2016: 1689,
    }
    for yr, amt in debt_data.items():
        add_earning(yr, "debt securities and loans", amt)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Synthetic finance DB generator")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    # Ensure output directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        build_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
