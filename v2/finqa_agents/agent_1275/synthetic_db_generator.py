import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the non-augmented environment.
It creates a minimal SQLite database that contains just enough
information to compute the percentage of non-cash interest rate swap
losses included in fiscal 2005 debt repurchase costs.
"""

def create_connection(path: str):
    # Remove existing DB to start fresh (idempotent generator)
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table describing every component recorded as a debt repurchase cost.
    cur.execute(
        """
        CREATE TABLE debt_repurchase_costs (
            fiscal_year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (fiscal_year, category)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert data for fiscal year 2005 (values taken from the scenario text)
    data_2005 = [
        (2005, "total", 137.0),
        (2005, "noncash interest rate swap losses", 73.0),
        (2005, "purchase premium", 59.0),
        (2005, "noncash unamortized cost of issuance expense", 5.0),
    ]

    cur.executemany(
        "INSERT INTO debt_repurchase_costs (fiscal_year, category, amount_million) VALUES (?, ?, ?);",
        data_2005,
    )

    # A small amount of extra, irrelevant data (another fiscal year) to avoid over-simplification
    data_2006 = [
        (2006, "total", 0.0),
        (2006, "noncash interest rate swap losses", 0.0),
    ]
    cur.executemany(
        "INSERT INTO debt_repurchase_costs (fiscal_year, category, amount_million) VALUES (?, ?, ?);",
        data_2006,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
