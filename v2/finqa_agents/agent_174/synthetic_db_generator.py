import argparse
import sqlite3
from pathlib import Path

"""
This script creates a synthetic SQLite database which contains the **minimal** set of
information required to answer the question:

    "what percentage of total aggregate contractual obligations is composed of ?"

From the reasoning in `initial_solution.py`, we know that the relevant values are:
    • purchase obligations  = 45.5 (dollars in millions)
    • total obligations     = 359.1 (dollars in millions)

The correct percentage (rounded) is 13 %.

Database schema
===============
We purposefully split the information across two tables so that any future agent
will need to perform at least one join / multi-hop reasoning step:

1. obligations
   -------------
   id          INTEGER PRIMARY KEY
   category    TEXT              -- e.g. "purchase_obligations"
   amount_mm   REAL              -- amount in millions of dollars

2. obligations_summary
   -------------------
   id          INTEGER PRIMARY KEY (single row table)
   total_mm    REAL              -- total aggregate contractual obligations (in millions)

Only the data points required for the answer are inserted.  Additional, unrelated
rows can be introduced later in the *augmented* generator.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Detailed obligations by category
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL UNIQUE,
            amount_mm REAL NOT NULL
        )
        """
    )

    # Table holding pre-computed totals (mimics management's summary row)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations_summary (
            id INTEGER PRIMARY KEY CHECK (id = 1),  -- enforce single row
            total_mm REAL NOT NULL
        )
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert per-category amounts (values are in millions of dollars)
    data = [
        ("long_term_debt", 261.0),
        ("fixed_rate_interest", 22.4),
        ("operating_leases", 30.2),
        ("purchase_obligations", 45.5),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO obligations(category, amount_mm) VALUES(?, ?)", data
    )

    # Insert the summary row containing the total amount.
    cur.execute(
        "INSERT OR REPLACE INTO obligations_summary(id, total_mm) VALUES(1, ?)",
        (359.1,),
    )

    conn.commit()


def build_database(output_path: Path) -> None:
    if output_path.exists():
        output_path.unlink()  # start fresh each time

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
