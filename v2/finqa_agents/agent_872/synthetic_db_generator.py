import argparse
import os
import sqlite3

"""Synthetic database generator for the Entergy Wholesale Commodities net revenue scenario.

The database is intentionally minimal – it creates only the entities that are required
for computing the answer to the question:
    "What would net revenue have been in 2016 if there wasn't a gain from the
     FitzPatrick reimbursement agreement?"

Schema
------
1. wholesale_net_revenue
   ---------------------
   year INTEGER PRIMARY KEY
   net_revenue_millions INTEGER  -- reported value for the given year

2. revenue_components
   -------------------
   id INTEGER PRIMARY KEY AUTOINCREMENT
   year INTEGER                     -- fiscal year that the component belongs to
   description TEXT                 -- textual description of the component
   amount_millions INTEGER          -- signed amount contributing to the variance

Only 2016 data is inserted because it is sufficient for the current task.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS wholesale_net_revenue (
            year INTEGER PRIMARY KEY,
            net_revenue_millions INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            description TEXT,
            amount_millions INTEGER,
            FOREIGN KEY (year) REFERENCES wholesale_net_revenue(year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the synthetic records that reflect the scenario."""
    cur = conn.cursor()

    # Insert the reported 2016 net revenue
    cur.execute(
        "INSERT INTO wholesale_net_revenue (year, net_revenue_millions) VALUES (?, ?);",
        (2016, 1542),
    )

    # Insert each component that explains the 2015→2016 variance
    components_2016 = [
        (2016, "fitzpatrick reimbursement agreement", 41),
        (2016, "nuclear realized price changes", -149),
        (2016, "rhode island state energy center", -44),
        (2016, "nuclear volume", -36),
        (2016, "nuclear fuel expenses", 68),
        (2016, "other", -4),
    ]

    cur.executemany(
        "INSERT INTO revenue_components (year, description, amount_millions) VALUES (?, ?, ?);",
        components_2016,
    )

    conn.commit()


def build_database(db_path: str) -> None:
    # Ensure idempotency when the script is run multiple times.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()