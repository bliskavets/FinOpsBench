import argparse
import sqlite3
from pathlib import Path

"""
This script creates a tiny synthetic sqlite database that contains just enough
information to compute the percentage gain on Nike's sale of the Starter brand
business.  The goal at this (non-augmented) stage is to expose only the
minimal facts required by the correct plan while still forcing the future
agent to traverse the data via tools.

Schema
======
Table: divestitures
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    brand           TEXT            -- name of the divested brand / business
    sale_date       TEXT            -- ISO date string (not needed for answer but realistic)
    proceeds_mn     REAL            -- sale proceeds in millions USD
    gain_mn         REAL            -- gain recognised on sale in millions USD

Only one record – the Starter brand sale – is inserted.  No other tables are
created at this stage.
"""

def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single table we need for now
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS divestitures (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            brand       TEXT NOT NULL,
            sale_date   TEXT NOT NULL,
            proceeds_mn REAL NOT NULL,
            gain_mn     REAL NOT NULL
        )
        """
    )

    # Insert the Starter brand transaction (numbers in millions)
    cur.execute(
        """
        INSERT INTO divestitures (brand, sale_date, proceeds_mn, gain_mn)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Starter",
            "2007-12-17",  # ISO date
            60.0,
            28.6,
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the parent directory exists (helpful in CI environments)
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()