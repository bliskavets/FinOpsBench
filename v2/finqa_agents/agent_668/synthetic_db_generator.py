import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the financial-statement scenario.

For the purpose of answering the question
    "In 2009 what was the gross adjustment to the unrecognized tax benefits
    balance based on the federal and state settlements (in millions)?"
we only need to store information about the individual settlement items that
occurred in 2009.  These items are:

1. Federal – DOJ / IRS dispute regarding risk-management companies    299.6
2. Federal – IRS accounting-method change (captive insurance premiums)  62.6
3. State   – Various state matters                                     5.8

The required gross adjustment is the sum of these three amounts: 367.9 ≈ 368.

The database schema therefore comprises a single table ``settlements`` whose
rows represent individual settlement adjustments.  Only the data that are
strictly necessary to compute the answer are inserted.  Extra columns (e.g.
``description``) are included to allow more elaborate reasoning paths in later
steps, but they play no role for the initial environment.
"""

def create_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure a fresh build each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE settlements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            category        TEXT    NOT NULL,        -- 'federal' or 'state'
            description     TEXT,
            amount_million  REAL    NOT NULL         -- positive magnitude
        );
        """
    )

    # ------------------------------------------------------------------
    # Data rows required for the task
    # ------------------------------------------------------------------
    settlements_rows = [
        # year, category, description,                                      amount
        (2009, 'federal', 'Risk-management companies dispute (DOJ / IRS)',     299.6),
        (2009, 'federal', 'Captive-insurance premiums accounting method',       62.6),
        (2009, 'state',   'Aggregate of various state matters',                 5.8),
    ]

    cur.executemany(
        "INSERT INTO settlements (year, category, description, amount_million) VALUES (?,?,?,?)",
        settlements_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
