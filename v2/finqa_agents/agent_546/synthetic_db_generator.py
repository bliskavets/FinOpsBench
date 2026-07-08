import argparse
import sqlite3
from pathlib import Path

"""
This script builds a **minimal** SQLite database that contains just enough structured
information so that a tool-using agent can recover the yearly interest expense
attached to the Certegy merger unsecured notes.

Database: synthetic_finance.db (or user provided path)

Schema
======
1. mergers                – one row per merger the company has completed
   id              INTEGER  PRIMARY KEY
   name            TEXT     – human readable name of the merger (e.g. "Certegy")
   close_year      INTEGER  – year the deal closed (not really used but makes DB look real)

2. debt_instruments        – one row per debt instrument that resulted from / is associated
                              with a particular merger
   id              INTEGER  PRIMARY KEY
   merger_id       INTEGER  – FK → mergers.id
   description     TEXT
   principal_musd  REAL     – principal in *millions* of USD
   coupon_percent  REAL     – annual coupon / fixed rate percentage
   maturity_year   INTEGER  – year when the note matures (2008)
   payment_freq    TEXT     – coupon frequency (e.g. "semi-annual")

Only *one* instrument row is actually needed for the task, but having two unrelated
rows makes the DB a little less trivial while not interfering with the correct
answer.
"""

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """CREATE TABLE mergers (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT NOT NULL,
                close_year   INTEGER
            );"""
    )

    cur.execute(
        """CREATE TABLE debt_instruments (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                merger_id        INTEGER NOT NULL,
                description      TEXT,
                principal_musd   REAL,
                coupon_percent   REAL,
                maturity_year    INTEGER,
                payment_freq     TEXT,
                FOREIGN KEY (merger_id) REFERENCES mergers(id)
            );"""
    )

    # Populate data ---------------------------------------------------------
    # 1) Our target merger & notes
    cur.execute("INSERT INTO mergers (name, close_year) VALUES (?, ?);", ("Certegy", 2006))
    certegy_id = cur.lastrowid

    cur.execute(
        """INSERT INTO debt_instruments
                (merger_id, description, principal_musd, coupon_percent, maturity_year, payment_freq)
             VALUES (?, ?, ?, ?, ?, ?);""",
        (
            certegy_id,
            "Unsecured fixed-rate notes issued in Certegy merger",
            200.0,          # $200 million
            4.75,           # 4.75 % annual coupon
            2008,
            "semi-annual",
        ),
    )

    # 2) Add an extra unrelated instrument to make the DB slightly noisy
    cur.execute("INSERT INTO mergers (name, close_year) VALUES (?, ?);", ("ExampleAcq", 2005))
    other_id = cur.lastrowid
    cur.execute(
        """INSERT INTO debt_instruments
                (merger_id, description, principal_musd, coupon_percent, maturity_year, payment_freq)
             VALUES (?, ?, ?, ?, ?, ?);""",
        (
            other_id,
            "Senior secured term loan for ExampleAcq",
            350.0,
            5.50,
            2012,
            "quarterly",
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written."
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
