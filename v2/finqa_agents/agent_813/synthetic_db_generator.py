import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Finance DB Generator (basic version)
# -----------------------------------------------------------------------------
# The purpose of this script is to create the **minimal** database schema and
# data necessary to answer the question:
#    "What percentage of total square feet of floor space by business segment
#     at December 31, 2013 is in Missiles and Fire Control?"
# -----------------------------------------------------------------------------
# Schema
#   floor_space(
#       id           INTEGER PRIMARY KEY AUTOINCREMENT,
#       segment      TEXT    NOT NULL,
#       owned        REAL,
#       leased       REAL,
#       gov_owned    REAL,
#       total        REAL
#   )
# -----------------------------------------------------------------------------
# Only the rows that appear in the table excerpt from the scenario are stored
# (including the overall "total" row so that the percentage can be derived).
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS floor_space (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            segment   TEXT NOT NULL,
            owned     REAL,
            leased    REAL,
            gov_owned REAL,
            total     REAL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data_rows = [
        # segment, owned, leased, gov_owned, total
        ("Aeronautics",                               5.8, 2.7, 14.2, 22.7),
        ("Information Systems & Global Solutions",  2.5, 5.7, 0.0,  8.2),
        ("Missiles and Fire Control",                4.2, 5.1, 1.3, 10.6),
        ("Mission Systems and Training",             5.8, 5.3, 0.4, 11.5),
        ("Space Systems",                            8.5, 1.6, 7.9, 18.0),
        ("Corporate Activities",                     3.0, 0.9, 0.0,  3.9),
        ("Total",                                   29.8,21.3,23.8, 74.9),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO floor_space (segment, owned, leased, gov_owned, total)
        VALUES (?, ?, ?, ?, ?)
        """,
        data_rows,
    )
    conn.commit()


def main(db_path: Path):
    # Remove existing DB to ensure idempotency when script is re-run
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    main(args.output)
