import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal synthetic SQLite database that contains the
information required to answer the question:

    "What is the range between the shortest and longest length of leases for
    retail space, in years?"

The database is meant to be an abstraction of a real-world financial database.
Only the data necessary to compute the answer is stored, nothing more.  (Extra
noise tables / rows will be added later in the augmented version.)

Schema (v1):
-------------
1. lease_terms
   • id           INTEGER PRIMARY KEY
   • space_type   TEXT              — e.g., "retail", "office", "warehouse"
   • min_years    INTEGER           — shortest lease term for the space type
   • max_years    INTEGER           — longest lease term for the space type

For this base database we insert three illustrative rows.  Only the retail row
is required to compute the correct answer, the rest is harmless filler.
"""

def create_database(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency for repeated calls)
    cur.execute("DROP TABLE IF EXISTS lease_terms")

    # Create table
    cur.execute(
        """
        CREATE TABLE lease_terms (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            space_type TEXT    NOT NULL,
            min_years  INTEGER NOT NULL,
            max_years  INTEGER NOT NULL
        )
        """
    )

    # Insert data — numbers mirror the scenario description (5 to 20 years)
    lease_rows = [
        ("retail", 5, 20),        # The one we actually care about
        ("office", 3, 10),        # Irrelevant extra rows to look realistic
        ("warehouse", 1, 25)      # Irrelevant extra rows
    ]
    cur.executemany(
        "INSERT INTO lease_terms (space_type, min_years, max_years) VALUES (?, ?, ?)",
        lease_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
