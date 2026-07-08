import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the News Corp NOL scenario.

The database contains only the entities strictly required to compute the
requested ratio:
  1. Net-operating-loss (NOL) carry-forwards by jurisdiction.
  2. Tax‐credit carry-forwards that reduce the States NOL base.

Schema
------
1. nol_carryforwards
   id               INTEGER PRIMARY KEY
   as_of_date       TEXT     -- ISO date, e.g. "2016-06-30"
   jurisdiction     TEXT     -- e.g. "U.S. Federal", "U.S. States"
   expiration       TEXT     -- free-form text from the disclosure
   amount_millions  REAL     -- positive number, millions USD

2. tax_credit_carryforwards
   id               INTEGER PRIMARY KEY
   as_of_date       TEXT
   credit_type      TEXT     -- e.g. "Foreign Tax", "R&D", "State", "Non-U.S."
   jurisdiction     TEXT     -- jurisdiction to which the credit relates
   amount_millions  REAL

Only the 30-June-2016 snapshot is populated because the task concerns that
specific reporting date.  Additional rows (other dates or jurisdictions) can
be introduced at the "augmented" stage to increase complexity.
"""

SNAPSHOT_DATE = "2016-06-30"

# ---------------------------------------------------------------------------
# Seed data reflected from the scenario disclosure
# ---------------------------------------------------------------------------
NOL_ROWS = [
    #  jurisdiction,   expiration,        amount (in millions)
    (SNAPSHOT_DATE, "U.S. Federal", "2021 to 2036", 858.0),
    (SNAPSHOT_DATE, "U.S. States",  "Various",      581.0),
]

CREDIT_ROWS = [
    # credit_type,          jurisdiction, amount (in millions)
    ("Foreign Tax",        "U.S. Federal", 22.0),
    ("R&D",                "U.S. Federal", 4.0),
    ("Non-U.S.",           "Non-U.S.",     5.0),
    ("State",              "U.S. States",  8.0),
]

# ---------------------------------------------------------------------------
# Main generator routine
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nol_carryforwards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,
            jurisdiction TEXT NOT NULL,
            expiration TEXT,
            amount_millions REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_credit_carryforwards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,
            credit_type TEXT NOT NULL,
            jurisdiction TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO nol_carryforwards (as_of_date, jurisdiction, expiration, amount_millions) VALUES (?, ?, ?, ?);",
        NOL_ROWS,
    )
    cur.executemany(
        "INSERT INTO tax_credit_carryforwards (as_of_date, credit_type, jurisdiction, amount_millions) VALUES (?, ?, ?, ?);",
        [(SNAPSHOT_DATE, ct, juris, amt) for ct, juris, amt in CREDIT_ROWS],
    )
    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for NOL ratio task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start from a clean slate each time

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_seed_data(conn)

    print(f"Synthetic database generated at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
