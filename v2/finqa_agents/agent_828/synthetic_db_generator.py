import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal SQLite database containing the information needed
    to determine what percentage of the valuation relates to post-merger
    services for the July 1 2011 performance share unit grant.
    """

    # Remove existing DB to start fresh (helps in repeated runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Create schema ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE valuation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            valuation_date TEXT NOT NULL,   -- ISO format e.g. 2011-07-01
            fair_value_millions REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            valuation_id INTEGER     NOT NULL,
            allocation_description TEXT NOT NULL,
            amount_millions REAL     NOT NULL,
            FOREIGN KEY (valuation_id) REFERENCES valuation(id)
        );
        """
    )

    # --- Insert synthetic data ------------------------------------------
    # Single valuation record representing the July 1 2011 Monte-Carlo
    # valuation of legacy Frontier performance share units.
    cur.execute(
        """
        INSERT INTO valuation (description, valuation_date, fair_value_millions)
        VALUES (?, ?, ?);
        """,
        (
            "Performance share units (legacy Frontier)",  # description
            "2011-07-01",                                # valuation_date
            8.6                                           # total fair value in millions
        ),
    )
    valuation_id = cur.lastrowid

    # Allocation: the portion related to post-merger services.
    cur.execute(
        """
        INSERT INTO valuation_allocations (valuation_id, allocation_description, amount_millions)
        VALUES (?, ?, ?);
        """,
        (
            valuation_id,
            "Post-merger services",
            7.3,  # amount in millions
        ),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database file to be generated.",
    )
    args = parser.parse_args()

    create_database(args.output)
