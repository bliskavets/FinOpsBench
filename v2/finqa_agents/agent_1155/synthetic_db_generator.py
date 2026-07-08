import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that contains exactly the
information required to answer the question:

"What are the average asset retirement obligations as of January 1 2002 and
2003 in millions?"

Schema
------
Table: asset_retirement_obligations
    - year INTEGER            -- calendar year of the balance (2002, 2003, ...)
    - reference_date TEXT     -- textual representation of the reference date
    - amount_millions REAL    -- obligation amount in millions of USD

Only two rows (for 2002 and 2003, reference date = 'January 1') are required
for the minimal environment.
"""

def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Create the required table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_retirement_obligations (
            year INTEGER NOT NULL,
            reference_date TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, reference_date)
        );
        """
    )

    # Insert the two needed rows.
    data = [
        (2003, "January 1", 339.0),
        (2002, "January 1", 316.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO asset_retirement_obligations (year, reference_date, amount_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for finance QA task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
