import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
This script creates a small SQLite database that contains exactly the
information required to calculate the answer to the question:
"What percentage of total long-term assets under supervision are comprised
of fixed income in 2016?"

Database design (minimal version):
    Table: aus_assets  (AUS – Assets Under Supervision)
        id               INTEGER PRIMARY KEY AUTOINCREMENT
        asset_class      TEXT         -- e.g. "fixed income"
        year             INTEGER      -- calendar year
        amount_billion   REAL         -- numeric value in billions

Only two rows are strictly necessary for the computation, but we also
insert a handful of distractor rows from other years/asset classes to make
the table look a bit more realistic.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aus_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_billion REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    records = [
        # Data relevant to the answer
        ("fixed income", 2016, 578.0),
        ("total long-term", 2016, 983.0),

        # Some additional (irrelevant) rows for realism
        ("equity", 2016, 256.0),
        ("alternative investments", 2016, 149.0),
        ("liquidity products", 2016, 326.0),

        # Prior years
        ("fixed income", 2015, 530.0),
        ("total long-term", 2015, 922.0),
        ("fixed income", 2014, 499.0),
        ("total long-term", 2014, 869.0),
    ]
    conn.executemany(
        "INSERT INTO aus_assets (asset_class, year, amount_billion) VALUES (?, ?, ?);",
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for AUS data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output sqlite database path.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
