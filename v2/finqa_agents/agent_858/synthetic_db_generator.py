import argparse
import sqlite3
from pathlib import Path

"""
This script builds a **minimal** SQLite database that contains exactly the
information required to compute the answer to the question:
    "What was the net foreign exchange rate in 2015 (in millions)?"

Schema (single table, straightforward on-purpose for the initial environment):

    CREATE TABLE impacts (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        risk_type       TEXT NOT NULL,              -- e.g. "foreign exchange rates"
        year            INTEGER NOT NULL,           -- e.g. 2015
        adverse_mn      INTEGER NOT NULL,           -- signed value, negative for adverse
        positive_mn     INTEGER NOT NULL            -- signed value, positive for positive impact
    );

Rows are inserted for all combinations that appeared in the narrative so that
they look realistic, but only the foreign-exchange-2015 row is strictly
required to answer the target question.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # (Re)create table
    cur.execute("DROP TABLE IF EXISTS impacts")
    cur.execute(
        """
        CREATE TABLE impacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            risk_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            adverse_mn INTEGER NOT NULL,
            positive_mn INTEGER NOT NULL
        )
        """
    )

    # Populate with the figures taken from the narrative table
    rows = [
        ("foreign exchange rates", 2015, -254, 273),
        ("foreign exchange rates", 2014, -164, 173),
        ("interest rates", 2015, -13, 9),
        ("interest rates", 2014, -4, 3),
        ("commodity prices", 2015, -1, 1),
        ("commodity prices", 2014, -1, 1),
    ]

    cur.executemany(
        "INSERT INTO impacts (risk_type, year, adverse_mn, positive_mn) VALUES (?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists, then build DB
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_database(db_path)


if __name__ == "__main__":
    main()