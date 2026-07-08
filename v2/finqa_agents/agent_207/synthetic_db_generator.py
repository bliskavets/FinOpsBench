import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal synthetic SQLite database that contains just enough
information to allow an agent (via the forthcoming tools) to answer the
question:

    "Of the aggregate consideration for the Greenline acquisition, what
     percentage was in cash?"

Schema
------
1. acquisitions
   id                INTEGER PRIMARY KEY
   target_name       TEXT                 -- name of the company acquired
   acquisition_date  TEXT                 -- ISO date string, not used but realistic
   total_price_usd   REAL                 -- aggregate consideration (in thousands)

2. consideration_components
   acquisition_id    INTEGER             -- FK to acquisitions.id
   component_name    TEXT                -- e.g. "cash", "goodwill", etc.
   amount_usd        REAL                -- amount for the component (in thousands)

Only the rows that are strictly required for computing the cash percentage are
inserted.  The amounts replicate the values appearing in the original scenario
(in thousands of USD).
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            target_name TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            total_price_usd REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE consideration_components (
            acquisition_id INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )

    # Insert the Greenline acquisition (all figures are in thousands of USD)
    # Note: The original narrative says total purchase price = 42,418 (i.e. $42.418m)
    cur.execute(
        """
        INSERT INTO acquisitions (target_name, acquisition_date, total_price_usd)
        VALUES (?, ?, ?)
        """,
        ("Greenline Financial Technologies, Inc.", "2008-03-05", 42418),
    )
    acquisition_id = cur.lastrowid

    # Insert the relevant consideration components
    components = [
        ("cash", 6406),
        ("accounts receivable", 2139),
        ("amortizable intangibles", 8330),
        ("goodwill", 29405),
        ("deferred tax assets net", 3410),
        ("other assets including investment in tradehelm", 1429),
        ("accounts payable accrued expenses and deferred revenue", -8701),
    ]

    cur.executemany(
        """
        INSERT INTO consideration_components (acquisition_id, component_name, amount_usd)
        VALUES (?, ?, ?)
        """,
        [(acquisition_id, name, amt) for name, amt in components],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB if any to start clean
    if db_path.exists():
        db_path.unlink()

    build_database(db_path)


if __name__ == "__main__":
    main()