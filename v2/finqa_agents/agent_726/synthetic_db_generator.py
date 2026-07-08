import argparse
import sqlite3
import os

# ----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# ----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to calculate the R&D expense growth rate between 2012
# and 2013.
#
# Schema
#   rnd_expenses
#       year            INTEGER  PRIMARY KEY
#       expense_million REAL     -- value of R&D expenses in millions USD
# ----------------------------------------------------------------------------

RND_EXPENSE_DATA = [
    (2012, 104.0),
    (2013, 85.0),
    (2014, 86.0)  # 2014 is included for context but is not needed for answer
]

def build_database(db_path: str):
    """Create SQLite DB with the R&D expense data."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS rnd_expenses")

    # Create table
    cur.execute(
        """
        CREATE TABLE rnd_expenses (
            year INTEGER PRIMARY KEY,
            expense_million REAL NOT NULL
        )
        """
    )

    # Insert synthetic data
    cur.executemany(
        "INSERT INTO rnd_expenses (year, expense_million) VALUES (?, ?)",
        RND_EXPENSE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)

    # Simple confirmation print (not strictly required)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
