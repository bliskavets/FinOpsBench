import argparse
import sqlite3
import os


def create_schema(conn):
    cur = conn.cursor()
    # Drop any existing table so that reruns are idempotent.
    cur.execute("DROP TABLE IF EXISTS lease_payments;")
    # A single table is enough for the initial (non-augmented) environment.
    cur.execute(
        """
        CREATE TABLE lease_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_type TEXT NOT NULL,           -- 'operating' or 'capital'
            year_label TEXT NOT NULL,          -- e.g. '2010', 'later years', 'total minimum lease payments'
            amount_millions INTEGER NOT NULL   -- amount in millions of dollars (integer to keep things simple)
        );
        """
    )
    conn.commit()


def populate_data(conn):
    """Populate the table with the figures that are necessary (and a few extras
    that match the narrative). Amounts are taken directly from the sample
    disclosure – stored as *millions* of dollars just like the source.
    """
    data_rows = [
        # Operating lease obligations
        ("operating", "2010", 576),
        ("operating", "2011", 570),
        ("operating", "2012", 488),
        ("operating", "2013", 425),
        ("operating", "2014", 352),
        ("operating", "later years", 2901),
        ("operating", "total minimum lease payments", 5312),
        # Capital lease obligations (included for completeness although not
        # needed to answer the target question).
        ("capital", "2010", 290),
        ("capital", "2011", 292),
        ("capital", "2012", 247),
        ("capital", "2013", 256),
        ("capital", "2014", 267),
        ("capital", "later years", 1623),
        ("capital", "total minimum lease payments", 2975),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO lease_payments (lease_type, year_label, amount_millions) VALUES (?, ?, ?);",
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for lease payments disclosure.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure we start from a clean slate if a database already exists.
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