import argparse
import sqlite3
from pathlib import Path


def create_schema_and_seed(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop tables if they already exist (for idempotence)
    cur.execute("DROP TABLE IF EXISTS capital_lease_payments;")
    cur.execute("DROP TABLE IF EXISTS lease_percentages;")

    # 1. Table holding the schedule of future minimum capital lease payments (in millions)
    cur.execute(
        """
        CREATE TABLE capital_lease_payments (
            year TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert rows – values are taken from the disclosure in the scenario
    capital_rows = [
        ("2014", 272),
        ("2015", 260),
        ("2016", 239),
        ("2017", 247),
        ("2018", 225),
        ("later_years", 957),  # aggregate bucket for years beyond 2018
    ]
    cur.executemany("INSERT INTO capital_lease_payments (year, amount_millions) VALUES (?, ?);", capital_rows)

    # 2. Table capturing percentages that relate categories to capital lease payments
    cur.execute(
        """
        CREATE TABLE lease_percentages (
            category TEXT PRIMARY KEY,
            percentage REAL NOT NULL  -- stored as plain percent, e.g. 94.0 means 94%
        );
        """
    )

    # In the scenario, approximately 94% of capital lease payments relate to locomotives
    cur.execute("INSERT INTO lease_percentages (category, percentage) VALUES (?, ?);", ("locomotives", 94.0))

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for lease data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema_and_seed(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()