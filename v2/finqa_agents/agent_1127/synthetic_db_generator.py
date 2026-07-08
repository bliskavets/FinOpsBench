import argparse
import sqlite3

"""
Synthetic Database Generator for the MarketAxess acquisition example.

The script builds a minimal SQLite database that contains just enough
information to answer the question:
    "What percentage of the purchase price makes up other assets including investment in tradehelm?"

It creates a single table, purchase_price_allocation, which stores each
allocation line item and its associated monetary amount (in thousands of
USD, matching the original disclosure).  The database can be trivially
extended later, but for the initial environment we keep it focused.

Usage (from command line):
    python synthetic_db_generator.py --output synthetic_finance.db

If the --output argument is omitted, the database will be written to
"synthetic_finance.db" in the current directory.
"""

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Create table -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_price_allocation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL  -- monetary amount in thousands of USD
        );
        """
    )

    # Populate table ---------------------------------------------------------
    data = [
        ("cash", 6406.0),
        ("accounts receivable", 2139.0),
        ("amortizable intangibles", 8330.0),
        ("goodwill", 29405.0),
        ("deferred tax assets net", 3410.0),
        ("other assets including investment in tradehelm", 1429.0),
        (
            "accounts payable accrued expenses and deferred revenue",
            -8701.0,
        ),
        ("total purchase price", 42418.0),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO purchase_price_allocation (category, amount) VALUES (?, ?);",
        data,
    )

    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        build_db(conn)
        print(f"Synthetic finance database generated at: {output_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    main(args.output)