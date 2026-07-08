import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic database generator for the AFUDC scenario
# -----------------------------------------------------------------------------
# This script creates a SQLite database containing the minimum schema necessary
# to answer the question:
#     "What was 2018 allowance for borrowed funds used during construction as a
#      percentage of allowance for other funds used during construction?"
#
# Schema (v1 – non-augmented):
#   Table: afudc_allowances
#       year            INTEGER
#       allowance_type  TEXT       -- "other" | "borrowed"
#       amount          REAL       -- dollar amount in millions
#       PRIMARY KEY (year, allowance_type)
#
# The script populates the table with data for 2016-2018 exactly matching the
# values found in the original narrative table.
# -----------------------------------------------------------------------------


DATA = [
    # year, allowance_type, amount
    (2018, "other",    24.0),
    (2018, "borrowed", 13.0),
    (2017, "other",    19.0),
    (2017, "borrowed",  8.0),
    (2016, "other",    15.0),
    (2016, "borrowed",  6.0),
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS afudc_allowances (
            year            INTEGER NOT NULL,
            allowance_type  TEXT    NOT NULL,
            amount          REAL    NOT NULL,
            PRIMARY KEY (year, allowance_type)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO afudc_allowances (year, allowance_type, amount) VALUES (?, ?, ?);",
        DATA,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite database will be stored.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
