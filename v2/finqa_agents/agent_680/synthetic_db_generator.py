import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
This script builds a **minimal** SQLite database that contains exactly the
pieces of structured information required to answer the question:
"What is the total of dollars brought in by the aerospace end market segment
in 2015?"

The calculation needs two factual inputs that we store in the DB:
1. Total third-party sales for 2015 in Alcoa’s “Engineered Products and
   Solutions” (EPS) segment – 5,342 (million) dollars.
2. The share of those sales that derives from the Aerospace end-market –
   70 % (the narrative says “more than 70 % (70 %) … are from the aerospace
   end market”; we model the explicit number 70 %).

The schema is intentionally simple at this stage because later steps will
expand it.  Two tables are created:
    segment_sales(
        segment           TEXT,
        year              INTEGER,
        metric            TEXT,   -- e.g. "third_party_sales"
        amount            REAL
    )

    segment_market_share(
        segment           TEXT,
        market            TEXT,   -- e.g. "aerospace"
        share_percentage  REAL    -- stored as a number such as 70.0 for 70 %
    )

Both tables get exactly one row each that is relevant to the problem.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_sales (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (segment, year, metric)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_market_share (
            segment TEXT NOT NULL,
            market TEXT NOT NULL,
            share_percentage REAL NOT NULL,
            PRIMARY KEY (segment, market)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate with the minimal indispensable facts
    # ------------------------------------------------------------------
    cur.execute(
        """
        INSERT OR REPLACE INTO segment_sales (segment, year, metric, amount)
        VALUES (?, ?, ?, ?)
        """,
        (
            "engineered products and solutions",  # segment
            2015,                                 # year
            "third_party_sales",                 # metric
            5342.0                                # amount (USD millions)
        ),
    )

    cur.execute(
        """
        INSERT OR REPLACE INTO segment_market_share (segment, market, share_percentage)
        VALUES (?, ?, ?)
        """,
        (
            "engineered products and solutions",  # segment
            "aerospace",                          # market
            70.0                                   # percent
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the EPS scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
