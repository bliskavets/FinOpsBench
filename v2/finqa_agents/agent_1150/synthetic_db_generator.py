import argparse
import sqlite3
import os

"""
Synthetic database generator for the financial acquisition scenario.
The database is purposely minimal for the initial environment – it only
stores the numerical components necessary to compute the requested ratio.
"""

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One table is sufficient for the simple version of the environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER,
            component_name TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Data derived from the scenario table (amounts are in thousands).
    data = [
        # acquisition_id, component_name, amount
        (1, "customer_related_intangible_assets", 143400),
        (1, "liabilities", -150),
        (1, "total_identifiable_net_assets", 143250),
        (1, "goodwill", 94250),
        (1, "total_purchase_consideration", 237500),
    ]
    cur.executemany(
        "INSERT INTO acquisition_components (acquisition_id, component_name, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for acquisition scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved.")
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
