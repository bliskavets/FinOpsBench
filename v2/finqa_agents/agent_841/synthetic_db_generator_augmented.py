import argparse
import sqlite3
import os
from datetime import date

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* SQLite database than the minimal version.  The goal is to
retain the key data that lets an agent calculate the percentage change in the
outstanding *commercial paper* balances from 2007 to 2008 while adding extra
structure and distractor information that make the retrieval path less
trivial.

Schema (v2)
===========
1. instrument
       id INTEGER  PRIMARY KEY AUTOINCREMENT
       name        TEXT NOT NULL UNIQUE        -- e.g. "Commercial Paper"
       category    TEXT                        -- e.g. "Debt", "Facility"

2. balance
       id INTEGER  PRIMARY KEY AUTOINCREMENT
       instrument_id INTEGER NOT NULL          -- FK → instrument(id)
       report_date   TEXT NOT NULL             -- ISO YYYY-MM-DD
       amount        REAL NOT NULL             -- numerical figure (unit-agnostic)
       unit          TEXT NOT NULL             -- "billion", "million", etc.

Foreign-key support is *enabled* for integrity, although most SQLite builds
have it off by default.

Data highlights
---------------
•  Two records for the instrument "Commercial Paper" dated 2007-12-31 and
   2008-12-31 with balances 2.36 and 2.59 *billions* respectively – these are
   the critical facts required to answer the question.
•  Additional instruments (bank notes, lines of credit, European CP, …) and
   extra balance rows serve as distractors.
"""

def build_database(path: str):
    # Overwrite any existing database so that successive calls are deterministic
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE instrument (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL UNIQUE,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE balance (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            report_date   TEXT    NOT NULL,   -- YYYY-MM-DD
            amount        REAL    NOT NULL,
            unit          TEXT    NOT NULL,   -- "billion", "million", …
            FOREIGN KEY (instrument_id) REFERENCES instrument(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate instrument table
    # ------------------------------------------------------------------
    instruments = [
        ("Commercial Paper", "Debt"),
        ("Commercial Paper – Europe", "Debt"),   # distractor
        ("Bank Notes", "Debt"),
        ("Subordinated Bank Notes", "Debt"),
        ("Line of Credit", "Facility"),
    ]
    cur.executemany("INSERT INTO instrument (name, category) VALUES (?, ?);", instruments)

    # Helper that fetches the id we just inserted
    def iid(name: str) -> int:
        row = cur.execute("SELECT id FROM instrument WHERE name = ?;", (name,)).fetchone()
        assert row is not None, f"Instrument {name} missing right after insert!?"
        return row[0]

    # ------------------------------------------------------------------
    # 3. Populate balance table (critical + distractors)
    # ------------------------------------------------------------------
    balances = [
        # -------- Key data we *need* --------
        (iid("Commercial Paper"), "2007-12-31", 2.36, "billion"),
        (iid("Commercial Paper"), "2008-12-31", 2.59, "billion"),

        # -------- Distractors & noise --------
        (iid("Commercial Paper – Europe"), "2007-12-31", 1.10, "billion"),
        (iid("Commercial Paper – Europe"), "2008-12-31", 1.05, "billion"),

        (iid("Bank Notes"), "2007-12-31", 0.00, "billion"),
        (iid("Bank Notes"), "2008-12-31", 0.00, "billion"),

        (iid("Subordinated Bank Notes"), "2008-12-31", 300, "million"),
        (iid("Line of Credit"), "2008-12-31", 657, "million"),

        # Older year noise
        (iid("Commercial Paper"), "2006-12-31", 1.98, "billion"),
        (iid("Commercial Paper"), "2009-12-31", 2.42, "billion"),
    ]
    cur.executemany(
        """
        INSERT INTO balance (instrument_id, report_date, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        balances,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()