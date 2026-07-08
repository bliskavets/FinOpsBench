import argparse
import os
import sqlite3
from pathlib import Path

"""
This script builds a small SQLite database that contains the pieces of information
necessary to solve the question about Entergy New Orleans’ gross operating
revenues decrease.  Only the figures that correspond to **decreases** are stored
because the task ultimately boils down to summing those numbers.

Schema
------
Table: gross_operating_revenue_factors
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    factor_name     TEXT        -- human readable description of the factor
    direction       TEXT        -- either "increase" or "decrease"
    amount_million  REAL        -- numeric value in millions (NULL when n/a)

Although the narrative in the annual report lists three items contributing to
the decrease, only two of them have explicit numeric values (16.2 and 15.4).
The third item (formula-rate-plan decreases) is kept with a NULL amount for
completeness.
"""

def build_database(db_path: str) -> None:
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove old database if any (to guarantee idempotency)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE gross_operating_revenue_factors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            factor_name TEXT NOT NULL,
            direction TEXT CHECK(direction IN ('increase', 'decrease')) NOT NULL,
            amount_million REAL
        );
        """
    )

    # Insert the factors described in the scenario text
    factors = [
        ("Electric fuel cost recovery revenues", "decrease", 16.2),
        ("Gross gas revenues", "decrease", 15.4),
        ("Formula rate plan adjustments", "decrease", None),  # No explicit amount given
        # Note: we deliberately *do not* insert the offsetting increase item.
    ]

    cur.executemany(
        "INSERT INTO gross_operating_revenue_factors (factor_name, direction, amount_million) VALUES (?, ?, ?);",
        factors,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()