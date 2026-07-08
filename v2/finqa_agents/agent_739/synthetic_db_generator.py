import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite data-base that contains only the
information required to answer the question:
    "What percentage of the total purchase price consideration was
    identifiable intangible assets?"

Schema
======
acquisitions (
    id                          INTEGER PRIMARY KEY,
    company_name                TEXT,
    fiscal_year                 INTEGER,
    identifiable_intangibles_usd REAL,   -- stored in plain USD dollars
    total_purchase_price_usd     REAL    -- stored in plain USD dollars
)

Only one factual row – corresponding to the Synopsys/Synplicity deal – is
needed for the base (non-augmented) environment.
"""

def build_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    # 1. Create the acquisitions table
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            identifiable_intangibles_usd REAL NOT NULL,
            total_purchase_price_usd REAL NOT NULL
        );
        """
    )

    # 2. Insert the single required record
    #    Note: 80.0 million USD of identifiable intangible assets.
    #          192,803 thousand USD (i.e., 192.803 million) total purchase price.
    identifiable_intangibles = 80_000_000          # 80.0 million USD
    total_purchase_price = 192_803_000             # 192.803 million USD

    c.execute(
        """
        INSERT OR REPLACE INTO acquisitions (
            id, company_name, fiscal_year,
            identifiable_intangibles_usd,
            total_purchase_price_usd
        ) VALUES (?, ?, ?, ?, ?);
        """,
        (1, "Synopsys-Synplicity", 2008, identifiable_intangibles, total_purchase_price)
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for QA task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
