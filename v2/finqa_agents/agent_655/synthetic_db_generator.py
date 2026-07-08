import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
Creates a lightweight SQLite database that contains just enough structured
information to answer the financial question:
    "In 2018 what was the percent of the net cash used for financing activities
     used for the purchases of common stock?"

Database schema (minimal version):
1. cash_flow_financing
   - year INTEGER PRIMARY KEY
   - net_cash_financing REAL  -- Signed value (negative means net cash used)

2. financing_activity_details
   - year INTEGER
   - activity TEXT            -- e.g., "purchases_common_stock", "dividends", ...
   - amount REAL              -- Positive numbers representing the absolute amount of cash
   PRIMARY KEY (year, activity)

Only the rows required for the question are inserted (2018 & 2019 for realism).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop tables if they already exist (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS cash_flow_financing;")
    cur.execute("DROP TABLE IF EXISTS financing_activity_details;")

    # Table 1: yearly net cash from / (used for) financing activities
    cur.execute(
        """
        CREATE TABLE cash_flow_financing (
            year INTEGER PRIMARY KEY,
            net_cash_financing REAL
        );
        """
    )

    # Table 2: detailed breakdown of financing cash-flow items
    cur.execute(
        """
        CREATE TABLE financing_activity_details (
            year INTEGER,
            activity TEXT,
            amount REAL,
            PRIMARY KEY (year, activity),
            FOREIGN KEY (year) REFERENCES cash_flow_financing(year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data for 2018 (figures are in millions, as given in scenario description)
    cur.execute(
        "INSERT INTO cash_flow_financing (year, net_cash_financing) VALUES (?, ?);",
        (2018, -755.1),  # Negative indicates a net cash outflow
    )
    # Detailed activities for 2018
    cur.executemany(
        "INSERT INTO financing_activity_details (year, activity, amount) VALUES (?, ?, ?);",
        [
            (2018, "cash_dividends", 440.9),
            (2018, "purchases_common_stock", 195.1),
            (2018, "net_repayments_debt", 120.1),
        ],
    )

    # Data for 2019 (included to avoid degenerate one-row DB and add mild complexity)
    cur.execute(
        "INSERT INTO cash_flow_financing (year, net_cash_financing) VALUES (?, ?);",
        (2019, 1780.2),  # Positive indicates net cash provided by financing activities
    )
    cur.executemany(
        "INSERT INTO financing_activity_details (year, activity, amount) VALUES (?, ?, ?);",
        [
            (2019, "net_increase_debt", 2314.6),
            (2019, "cash_dividends", 467.9),
            (2019, "purchases_common_stock", 88.6),
        ],
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic financial SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    # Ensure output parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
