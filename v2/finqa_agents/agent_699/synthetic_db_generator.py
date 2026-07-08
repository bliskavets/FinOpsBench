import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script creates a very small SQLite database that contains exactly the
information required to compute the ratio of rental expense (net of sublease
income) in 2005 compared to 2004.

Schema
------
Table : financial_metrics
    - id            INTEGER PRIMARY KEY AUTOINCREMENT
    - metric_name   TEXT              -- e.g. "rental_expense_net"
    - year          INTEGER           -- 4-digit fiscal year
    - value_million REAL             -- stored in millions (as per scenario)

Only a handful of rows are inserted.  Two rows are strictly necessary for the
query (2004 & 2005 rental expense) but a few decoy rows are added to make the
DB look slightly more realistic.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency for repeated runs)
    cur.execute("DROP TABLE IF EXISTS financial_metrics")

    # Create schema
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name   TEXT NOT NULL,
            year          INTEGER NOT NULL,
            value_million REAL NOT NULL
        )
        """
    )

    # Insert the specific rental expense values from the scenario
    rental_expenses = [
        ("rental_expense_net", 2003, 223.0),
        ("rental_expense_net", 2004, 217.0),
        ("rental_expense_net", 2005, 254.0),
    ]

    # A handful of unrelated / decoy metrics (not required to answer the Q)
    decoys = [
        ("total_revenue", 2004, 32000.0),
        ("total_revenue", 2005, 34500.0),
        ("long_term_debt", 2005, 4033.0),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (metric_name, year, value_million) VALUES (?, ?, ?)",
        rental_expenses + decoys,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    build_database(db_path)

    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()