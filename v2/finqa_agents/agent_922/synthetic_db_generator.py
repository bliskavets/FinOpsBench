import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
This script creates a minimal SQLite database that captures the information
required to answer the question:
    "What was the average share price in 2012?"

Schema (non-augmented version)
==============================
Table: purchase_prices
    year        INTEGER   -- calendar year
    period      TEXT      -- purchase period label (H1 / H2)
    price       REAL      -- purchase price per share in USD

For each of the three years mentioned in the scenario (2013, 2012, 2011) we
insert two rows – one for each purchase period – using the prices stated in the
scenario text.

Year 2013 : 43.02, 50.47
Year 2012 : 34.52, 42.96   <-- these two are needed for the final answer
Year 2011 : 30.56, 35.61
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_prices (
            year   INTEGER NOT NULL,
            period TEXT    NOT NULL,
            price  REAL    NOT NULL,
            PRIMARY KEY (year, period)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        # year, period, price
        (2013, "H1", 43.02),
        (2013, "H2", 50.47),
        (2012, "H1", 34.52),
        (2012, "H2", 42.96),
        (2011, "H1", 30.56),
        (2011, "H2", 35.61),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO purchase_prices(year, period, price) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()