import argparse
import os
import sqlite3


def create_schema(conn: sqlite3.Connection):
    """Create minimal schema needed for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allocation_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            amount INTEGER NOT NULL -- stored in whole USD (in thousands as per source table)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert rows that reflect the values from the narrative table."""
    items = {
        "cash_paid": 373519,
        "fair_value_shares_follow_on_merger": 34054,
        "fair_value_equity_awards": 9383,
        "total_purchase_consideration": 416956,
        "goodwill": 247482,
        "identifiable_intangibles": 108867,
        "cash_and_other_assets": 137222,
        "liabilities_assumed": -76615,
        "total_purchase_allocation": 416956,
    }

    cur = conn.cursor()
    for name, amount in items.items():
        cur.execute(
            "INSERT OR REPLACE INTO allocation_items (name, amount) VALUES (?, ?)",
            (name, amount),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for purchase allocation question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be saved.",
    )
    args = parser.parse_args()

    # Remove existing DB if present to start clean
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
