import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

Creates a minimal SQLite database that stores the data necessary to
answer the question:
    "how bigger are the additions in comparison with the deductions during 2009?"

Schema (very small for the initial environment):
------------------------------------------------
Table: accumulated_depreciation
    year INTEGER              -- calendar year (e.g., 2008, 2009, 2010)
    category TEXT             -- either 'additions' or 'deductions'
    amount  INTEGER           -- absolute value in thousands USD

Only the rows that are strictly required to obtain the answer are
inserted. Values are taken directly from the scenario table.

Note: the amounts are stored as absolute (positive) integers so that any
ratio/percentage computations are straightforward.  The sign that
appeared in the textual schedule for deductions is already taken into
account (i.e. the table stored 11 144 rather than −11 144).
"""

DATA = [
    # year, category, amount (absolute value, in thousands USD)
    (2008, "additions", 103_698),
    (2008, "deductions", 11_869),

    (2009, "additions", 108_261),
    (2009, "deductions", 11_144),

    (2010, "additions", 108_261),  # the 2010 figure is not used, but kept for realism
    (2010, "deductions", 11_144),  # idem
]

def create_db(path: Path):
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS accumulated_depreciation;")

    cur.execute(
        """
        CREATE TABLE accumulated_depreciation (
            year      INTEGER NOT NULL,
            category  TEXT    NOT NULL CHECK (category IN ('additions', 'deductions')),
            amount    INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )

    cur.executemany(
        "INSERT INTO accumulated_depreciation (year, category, amount) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()