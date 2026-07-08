import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
This script builds a minimal SQLite database that contains just enough data to
re-create the floor-space table referenced in the 10-K excerpt.  The resulting
database will later be queried by the higher-level abstraction tools.

Table layout
============
floor_space
    segment TEXT PRIMARY KEY
    owned   REAL  -- square feet in millions
    leased  REAL
    government_owned REAL
    total   REAL

The data loaded mirrors the (corrected) numbers used in the initial_solution
script.  We intentionally omit the percentage calculation so that downstream
logic (or an agent) must compute it.
"""

def build_database(db_path: str):
    # Remove existing DB so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE floor_space (
            segment TEXT PRIMARY KEY,
            owned REAL,
            leased REAL,
            government_owned REAL,
            total REAL
        )
        """
    )

    # Data taken from the table in the scenario description.
    rows = [
        ("aeronautics", 5.2, 3.7, 15.2, 24.1),
        ("electronic systems", 10.3, 11.5, 7.1, 28.9),
        (
            "information systems & global solutions",
            2.6,
            7.9,
            0.0,  # the 2014 typo is ignored – not required for the calculation
            10.5,
        ),
        ("space systems", 8.6, 1.6, 0.9, 11.1),
        ("corporate activities", 2.9, 0.8, 0.0, 3.7),
        # Optionally include an overall total row (not required for computation)
        ("total", 29.6, 25.5, 23.2, 78.3),
    ]

    cur.executemany(
        "INSERT INTO floor_space VALUES (?,?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB with floor-space data"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to output SQLite database file",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
