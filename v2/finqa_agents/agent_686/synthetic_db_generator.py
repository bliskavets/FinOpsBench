import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic Finance DB Generator (simple version)
# -----------------------------------------------------------------------------
# This script creates a very small SQLite database that contains just enough
# information to answer the question:
#     "what percentage of total purchase allocation was goodwill?"
#
# We store the purchase-price allocation for Synopsys’ acquisition of Magma
# Design Automation.  The values are expressed in thousands of US dollars, as
# they appear in the disclosure.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_allocation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_item TEXT NOT NULL,
            amount_thousands REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the relevant line items."""

    # Source values (in thousands of dollars) – taken from the scenario text
    rows = [
        ("cash_paid", 543_437),
        ("fair_value_of_assumed_equity_awards", 6_797),
        ("total_purchase_consideration", 550_234),
        ("goodwill", 316_263),
        ("identifiable_intangibles", 184_300),
        ("cash_and_other_assets", 116_265),
        ("debt_and_liabilities_assumed", -66_594),
        ("total_purchase_allocation", 550_234),
    ]

    conn.executemany(
        "INSERT INTO purchase_allocation (line_item, amount_thousands) VALUES (?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create / overwrite database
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
