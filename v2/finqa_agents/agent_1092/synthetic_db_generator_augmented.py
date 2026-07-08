import argparse
import os
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a **richer and more fragmented** synthetic SQLite database
than the minimal one created in Step 2.  The new schema purposefully splits the
information necessary to compute the change in Asset Retirement Obligation
(ARO) balances across several tables and introduces additional, distracting
records that are *not* relevant to the answer.  The intent is to force an agent
(or any reasoning chain) to perform multiple hops and to discriminate between
useful and useless data.

Schema
======
1. liability_types
   * id           INTEGER  PRIMARY KEY
   * name         TEXT     -- human-readable label (e.g., "Asset Retirement Obligation")
   * category     TEXT     -- broad classification (e.g., "Environmental")

2. liability_balances
   * id                  INTEGER  PRIMARY KEY
   * liability_type_id   INTEGER  -- FK → liability_types.id
   * year                INTEGER
   * balance_million     REAL     -- balance at 31-Dec in millions USD
   * FOREIGN KEY(liability_type_id) REFERENCES liability_types(id)

3. unit_multipliers            (utility table; could be used by a tool)
   * unit        TEXT PRIMARY KEY
   * multiplier  REAL          -- factor to convert to absolute dollars

4. liability_notes   (purely distractor—never used to answer the question)
   * id           INTEGER PRIMARY KEY
   * liability_type_id INTEGER
   * note_text    TEXT

Inserted Data
-------------
liability_types
  1  Asset Retirement Obligation
  2  Deferred Financing Costs
  3  Project Development Costs
  4  Pension Obligation              (distractor)

liability_balances  (values in millions USD)
  ARO : 2001→23   2002→15   2003→29   2004→31
  Deferred Financing Costs          : random numbers
  Project Development Costs         : random numbers
  Pension Obligation                : random numbers

unit_multipliers
  "million_usd"  : 1_000_000
  "thousand_usd" : 1_000

liability_notes contains several irrelevant narrative strings.

The numeric answer requested by the original question is still reachable by
linking `liability_types` → `liability_balances` (years 2002 & 2003) and then
applying the multiplier found in `unit_multipliers`.
"""

def build_database(db_path: str):
    # Ensure the output directory exists and remove any old DB version for idempotency
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE liability_types (
            id        INTEGER PRIMARY KEY,
            name      TEXT NOT NULL UNIQUE,
            category  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE liability_balances (
            id                 INTEGER PRIMARY KEY,
            liability_type_id  INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            balance_million    REAL,
            FOREIGN KEY(liability_type_id)
                REFERENCES liability_types(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE unit_multipliers (
            unit        TEXT PRIMARY KEY,
            multiplier  REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE liability_notes (
            id                INTEGER PRIMARY KEY,
            liability_type_id INTEGER,
            note_text         TEXT,
            FOREIGN KEY(liability_type_id) REFERENCES liability_types(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables
    # ------------------------------------------------------------------
    # 1. liability_types
    liability_types = [
        (1, "Asset Retirement Obligation", "Environmental"),
        (2, "Deferred Financing Costs", "Financing"),
        (3, "Project Development Costs", "Construction"),
        (4, "Pension Obligation", "Employee Benefits"),
    ]
    cur.executemany(
        "INSERT INTO liability_types (id, name, category) VALUES (?, ?, ?);",
        liability_types,
    )

    # 2. liability_balances (values in millions)
    balances = [
        # ARO balances (id 1)
        (1, 1, 2001, 23.0),
        (2, 1, 2002, 15.0),
        (3, 1, 2003, 29.0),
        (4, 1, 2004, 31.0),  # distractor year
        # Deferred Financing Costs (id 2) – distractors
        (5, 2, 2002, 173.0),
        (6, 2, 2003, 202.0),
        # Project Development Costs (id 3) – distractors
        (7, 3, 2002, 45.5),
        (8, 3, 2003, 47.2),
        # Pension Obligation (id 4) – distractors
        (9, 4, 2002, 339.0),
        (10, 4, 2003, 361.0),
    ]
    cur.executemany(
        "INSERT INTO liability_balances (id, liability_type_id, year, balance_million)"
        " VALUES (?, ?, ?, ?);",
        balances,
    )

    # 3. unit_multipliers
    cur.executemany(
        "INSERT INTO unit_multipliers (unit, multiplier) VALUES (?, ?);",
        [
            ("million_usd", 1_000_000),
            ("thousand_usd", 1_000),
        ],
    )

    # 4. liability_notes (irrelevant narrative text)
    notes = [
        (1, 1, "Future remediation activities are expected to be minimal."),
        (2, 2, "Amortized using straight-line method over 10 years."),
        (3, 3, "Includes capitalized interest for substation development."),
        (4, 4, "Calculated by independent actuaries."),
    ]
    cur.executemany(
        "INSERT INTO liability_notes (id, liability_type_id, note_text) VALUES (?, ?, ?);",
        notes,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
