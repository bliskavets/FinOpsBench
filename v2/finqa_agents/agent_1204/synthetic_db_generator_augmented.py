"""synthetic_db_generator_augmented.py – *augmented* version of the synthetic
finance database generator.

The goal of the augmented DB is to introduce additional structure and noise so
that answering the original question (ratio between two 2018 AFUDC components)
requires navigating across multiple tables while still keeping the ground‐truth
reachable.

Schema (v2 – augmented)
-----------------------
1. table: allowance_types
       type_id      INTEGER PRIMARY KEY
       short_code   TEXT    UNIQUE  -- canonical identifier: "other", "borrowed", …
       full_name    TEXT            -- verbose label
       notes        TEXT            -- free-form (may be NULL)

2. table: allowances
       year         INTEGER            -- fiscal year
       type_id      INTEGER            -- FK → allowance_types.type_id
       amount       REAL               -- USD millions
       PRIMARY KEY (year, type_id)
       FOREIGN KEY (type_id) REFERENCES allowance_types(type_id)

3.  EXTRA / DISTRACTOR tables (not used by the correct plan but add complexity)
   a) table: reporting_currencies
          code TEXT PRIMARY KEY, description TEXT

   b) table: allowance_fx
          year         INTEGER
          type_id      INTEGER            -- FK → allowance_types
          currency     TEXT               -- FK → reporting_currencies
          amount       REAL               -- amount expressed in *currency*
          PRIMARY KEY (year, type_id, currency)
          FOREIGN KEY (type_id) REFERENCES allowance_types(type_id)
          FOREIGN KEY (currency) REFERENCES reporting_currencies(code)

Only the first *two* tables are necessary for the answer.  The others exist to
create wrong paths the agent could follow.
"""

from __future__ import annotations
import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Data to insert – derived from the narrative plus extra noise.
# ---------------------------------------------------------------------------
ALLOWANCE_TYPES = [
    # type_id, short_code, full_name, notes
    (1, "other",    "Allowance for OTHER funds used during construction",    None),
    (2, "borrowed", "Allowance for BORROWED funds used during construction", None),
    # Distractors – not relevant for the target question
    (3, "equity",   "Allowance for equity funds used during construction",  "introduced 2019"),
    (4, "ops",      "Operational & maintenance allowance",                "non-AFUDC category"),
]

ALLOWANCES = [
    # year, type_id, amount  (USD millions – numbers from narrative)
    (2018, 1, 24.0),  # other
    (2018, 2, 13.0),  # borrowed
    (2017, 1, 19.0),
    (2017, 2,  8.0),
    (2016, 1, 15.0),
    (2016, 2,  6.0),
    # Extra / noise rows
    (2019, 1, 28.0),
    (2019, 2, 14.0),
    (2020, 3,  5.0),   # equity allowance (distractor)
    (2018, 3,  4.5),
]

REPORTING_CURRENCIES = [
    ("USD", "United States Dollar"),
    ("CAD", "Canadian Dollar"),
]

# FX table includes the correct data *again* but expressed in multiple
# currencies; however tools in the augmented environment will purposefully
# *not* rely on this table for the final answer.  It exists to lure agents into
# unnecessary detours.
ALLOWANCE_FX = [
    # year, type_id, currency, amount
    (2018, 1, "USD", 24.0),
    (2018, 2, "USD", 13.0),
    (2018, 1, "CAD", 31.5),  # fictitious FX values just for noise
    (2018, 2, "CAD", 17.1),
]


# ---------------------------------------------------------------------------
# Helpers to (re)create schema and populate data.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowance_types (
            type_id     INTEGER PRIMARY KEY,
            short_code  TEXT UNIQUE NOT NULL,
            full_name   TEXT NOT NULL,
            notes       TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowances (
            year     INTEGER NOT NULL,
            type_id  INTEGER NOT NULL,
            amount   REAL    NOT NULL,
            PRIMARY KEY (year, type_id),
            FOREIGN KEY (type_id) REFERENCES allowance_types(type_id)
        );
        """
    )

    # Distractor schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_currencies (
            code TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowance_fx (
            year     INTEGER NOT NULL,
            type_id  INTEGER NOT NULL,
            currency TEXT    NOT NULL,
            amount   REAL    NOT NULL,
            PRIMARY KEY (year, type_id, currency),
            FOREIGN KEY (type_id) REFERENCES allowance_types(type_id),
            FOREIGN KEY (currency) REFERENCES reporting_currencies(code)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executemany(
        "INSERT OR REPLACE INTO allowance_types (type_id, short_code, full_name, notes) VALUES (?, ?, ?, ?);",
        ALLOWANCE_TYPES,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO allowances (year, type_id, amount) VALUES (?, ?, ?);",
        ALLOWANCES,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO reporting_currencies (code, description) VALUES (?, ?);",
        REPORTING_CURRENCIES,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO allowance_fx (year, type_id, currency, amount) VALUES (?, ?, ?, ?);",
        ALLOWANCE_FX,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite DB (useful for repeated runs)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
