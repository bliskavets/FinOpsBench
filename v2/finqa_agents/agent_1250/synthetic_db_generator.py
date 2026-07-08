import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a simple SQLite database that contains the minimal information
    required to compute the total premiums & ASO fees value asked in the
    scenario (12.525 billion). The information is stored in a single table
    where each entry represents a revenue‐related line item together with the
    percentage that line item represents of the overall total premiums & ASO
    fees bucket.

    Schema
    ------
    revenue_breakdown
        id                INTEGER PRIMARY KEY
        description       TEXT                -- e.g. "Tricare Administrative Services Fees"
        amount            REAL                -- numeric amount as given in the filing
        unit              TEXT                -- either "million" or "billion"
        percentage_of_total REAL              -- percentage value (e.g. 0.4 for 0.4 %)
    """

    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS revenue_breakdown")

    # Create schema
    cur.execute(
        """
        CREATE TABLE revenue_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            unit TEXT NOT NULL CHECK(unit IN ('million','billion')),
            percentage_of_total REAL NOT NULL
        )
        """
    )

    # Insert the two key rows that appear in the scenario text
    rows = [
        (
            "Tricare Administrative Services Fees",  # description
            50.1,                                     # amount
            "million",                               # unit
            0.4                                       # percentage of total premiums & ASO fees
        ),
        (
            "Tricare Premium Revenues",              # Secondary piece of information (not strictly needed
            2.4,                                      # amount
            "billion",                               # unit
            16.9                                      # percentage of total premiums & ASO fees
        )
    ]

    cur.executemany(
        """
        INSERT INTO revenue_breakdown (description, amount, unit, percentage_of_total)
        VALUES (?, ?, ?, ?)
        """,
        rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
