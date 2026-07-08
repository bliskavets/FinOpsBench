import argparse
import sqlite3
from pathlib import Path

"""
This script creates a very small synthetic SQLite database that mirrors the
information needed to answer the question:
    "What percent of the assets, purchased in the acquisition, are tangible?"

We model:
1. An "acquisitions" table to hold basic acquisition-level metadata
2. A "purchase_price_allocations" table that lists each asset class
   recognised in the acquisition together with its allocated amount

Only the single acquisition that is referenced in the scenario is populated,
together with its associated asset allocations drawn directly from the table
embedded in the scenario text.

The resulting SQLite file will be written to the location provided through the
--output argument (defaults to "synthetic_finance.db").
"""

def create_schema(con):
    cur = con.cursor()
    # Acquisition metadata (kept deliberately lean for step 2)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id            INTEGER PRIMARY KEY,
            name          TEXT NOT NULL,
            acquisition_date TEXT
        );
        """
    )

    # Purchase-price allocation for each acquisition
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_price_allocations (
            id         INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            asset_type TEXT NOT NULL,
            amount     REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )
    con.commit()


def seed_data(con):
    cur = con.cursor()

    # Clear potential previous runs so the script is idempotent
    cur.execute("DELETE FROM purchase_price_allocations;")
    cur.execute("DELETE FROM acquisitions;")

    # Insert the single acquisition from the scenario
    cur.execute(
        "INSERT INTO acquisitions (id, name, acquisition_date) VALUES (?, ?, ?);",
        (1, "GPAP Philippines", "2014-06-01")
    )

    # Data taken from the scenario table (amounts in thousands, i.e. $000s)
    allocations = [
        (1, 1, "goodwill", 6286.0),
        (2, 1, "customer-related intangible assets", 3248.0),
        (3, 1, "contract-based intangible assets", 952.0),
        (4, 1, "trademark", 224.0),
        (5, 1, "property and equipment", 300.0),
        (6, 1, "total assets acquired", 11010.0),
        (7, 1, "minority interest in equity of subsidiary", -132.0),
        (8, 1, "net assets acquired", 10878.0),
    ]
    cur.executemany(
        "INSERT INTO purchase_price_allocations (id, acquisition_id, asset_type, amount) VALUES (?, ?, ?, ?);",
        allocations,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for acquisition question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists (if any)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        seed_data(con)
    finally:
        con.close()

    print(f"Synthetic database generated at {db_path}")


if __name__ == "__main__":
    main()
