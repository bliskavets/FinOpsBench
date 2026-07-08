import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that stores information about annual
receivables collected by the company.  For the purposes of the current
question we only need the 2011 figure (18.8 billion), but we also store some
near-by years so the schema looks realistic and future questions could reuse
it without modification.

Schema
======
receivables_collected (
    year INTEGER PRIMARY KEY,   -- fiscal year-end (YYYY)
    amount_billion REAL        -- total cash collected from receivables in
                                -- that year, expressed in billions USD
)
"""

def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS receivables_collected")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE receivables_collected (
            year INTEGER PRIMARY KEY,
            amount_billion REAL NOT NULL
        )
        """
    )

    # Insert a small sample dataset.
    sample_rows = [
        (2009, 14.7),  # arbitrary historical figure
        (2010, 16.3),  # given in scenario (not strictly needed but nice to have)
        (2011, 18.8),  # key value needed to answer the question
        (2012, 19.4)   # placeholder for completeness
    ]
    cur.executemany("INSERT INTO receivables_collected (year, amount_billion) VALUES (?, ?)", sample_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    # Ensure parent directory exists.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)
    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
