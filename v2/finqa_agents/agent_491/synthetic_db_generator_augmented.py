"""Synthetic database *augmented* generator for the News-Corp NOL task.

Compared with the minimal generator, this version introduces a richer schema
and substantial extra data in order to lengthen the reasoning path and add
potential distractors for an agentic model.  Nevertheless, the ground-truth
figures necessary to obtain the correct answer (ratio = 1.58) are preserved in
the data set for the 30-Jun-2016 snapshot.

Schema (ER-style)  ────────────────────────────────────────────────────────────

    jurisdictions ─┐            credit_types ─┐
                   └─< nol_carryforwards    └─< tax_credit_carryforwards

1. jurisdictions
   id            INTEGER  PK AUTOINCREMENT
   name          TEXT     UNIQUE NOT NULL        -- e.g. "U.S. Federal"
   country       TEXT                                "United States"
   region        TEXT                                "North America"

2. credit_types
   id            INTEGER  PK AUTOINCREMENT
   name          TEXT  UNIQUE NOT NULL          -- e.g. "Foreign Tax"
   category      TEXT                           -- e.g. "Income-tax credit"

3. nol_carryforwards
   id               INTEGER  PK AUTOINCREMENT
   jurisdiction_id  INTEGER  FK → jurisdictions(id)
   as_of_date       TEXT     NOT NULL (ISO date string)
   expiration       TEXT
   amount_millions  REAL     NOT NULL

4. tax_credit_carryforwards
   id               INTEGER PK AUTOINCREMENT
   credit_type_id   INTEGER FK → credit_types(id)
   jurisdiction_id  INTEGER FK → jurisdictions(id)
   as_of_date       TEXT NOT NULL
   amount_millions  REAL NOT NULL

Design notes ────────────────────────────────────────────────────────────────
• Multiple reporting dates (2015-06-30, 2016-06-30, 2017-06-30) are added.
  Only the 2016 snapshot contains the exact figures required for the task;
  the rest are plausible distractors.
• Additional jurisdictions (e.g. Canada, Germany) and credit types
  ("Green-Energy", "Carbon") further increase noise.
• Using foreign-key tables forces the agent (through the future tooling) to
  perform joins, making raw SQL exploration harder.

This script can be executed stand-alone:
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date
from pathlib import Path
from typing import Dict

# ---------------------------------------------------------------------------
# Constants & seed data that reproduce the disclosure's 2016 numbers
# ---------------------------------------------------------------------------
SNAPSHOT_DATES = ["2015-06-30", "2016-06-30", "2017-06-30"]
KEY_DATE = "2016-06-30"  # the date relevant to the question

# Jurisdictions to be inserted.  First two are ESSENTIAL for the answer.
JURISDICTIONS = [
    ("U.S. Federal", "United States", "North America"),
    ("U.S. States", "United States", "North America"),
    ("Australia", "Australia", "Oceania"),
    ("U.K.", "United Kingdom", "Europe"),
    ("Other Foreign", "Multi-national", "Various"),
    # Noise jurisdictions
    ("Canada", "Canada", "North America"),
    ("Germany", "Germany", "Europe"),
]

# Credit-type master data.  First four are material to the task.
CREDIT_TYPES = [
    ("Foreign Tax", "Income-tax credit"),
    ("R&D", "Incentive credit"),
    ("State", "Income-tax credit"),
    ("Non-U.S.", "Income-tax credit"),
    # Noise credit types
    ("Green-Energy", "Environmental credit"),
    ("Carbon", "Environmental credit"),
]

# Material 2016 NOL & credit figures (must equal disclosure values)
MATERIAL_NOL_2016 = {
    "U.S. Federal": 858.0,
    "U.S. States": 581.0,
}
MATERIAL_CREDITS_2016 = {
    ("Foreign Tax", "U.S. Federal"): 22.0,
    ("R&D", "U.S. Federal"): 4.0,
    ("Non-U.S.", "Other Foreign"): 5.0,
    ("State", "U.S. States"): 8.0,
}

# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE jurisdictions (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            country  TEXT,
            region   TEXT
        );

        CREATE TABLE credit_types (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            category TEXT
        );

        CREATE TABLE nol_carryforwards (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            jurisdiction_id  INTEGER NOT NULL,
            as_of_date       TEXT    NOT NULL,
            expiration       TEXT,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id)
        );

        CREATE TABLE tax_credit_carryforwards (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            credit_type_id   INTEGER NOT NULL,
            jurisdiction_id  INTEGER NOT NULL,
            as_of_date       TEXT    NOT NULL,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY (credit_type_id)  REFERENCES credit_types(id),
            FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id)
        );
        """
    )
    conn.commit()


def seed_master_data(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert jurisdiction & credit-type rows.  Return mapping dicts."""
    cur = conn.cursor()

    # Jurisdictions
    cur.executemany(
        "INSERT INTO jurisdictions (name, country, region) VALUES (?, ?, ?);",
        JURISDICTIONS,
    )

    # Credit types
    cur.executemany(
        "INSERT INTO credit_types (name, category) VALUES (?, ?);",
        CREDIT_TYPES,
    )
    conn.commit()

    # Build lookup maps {name → id}
    juris_map = {
        name: _id for _id, name in conn.execute("SELECT id, name FROM jurisdictions;").fetchall()
    }
    credit_map = {
        name: _id for _id, name in conn.execute("SELECT id, name FROM credit_types;").fetchall()
    }
    return {"juris": juris_map, "credit": credit_map}


def random_amount(low: float = 50.0, high: float = 1200.0) -> float:
    """Utility to generate a random amount (rounded to 1 decimal place)."""
    return round(random.uniform(low, high), 1)


def populate_nol_data(conn: sqlite3.Connection, ids: Dict[str, Dict[str, int]]):
    cur = conn.cursor()

    # Insert the *material* 2016 NOL figures first.
    for juris_name, amount in MATERIAL_NOL_2016.items():
        cur.execute(
            """INSERT INTO nol_carryforwards
                    (jurisdiction_id, as_of_date, expiration, amount_millions)
                 VALUES (?, ?, ?, ?);""",
            (
                ids["juris"][juris_name],
                KEY_DATE,
                "2021 to 2036" if "Federal" in juris_name else "Various",
                amount,
            ),
        )

    # Insert other (noise) NOLs for multiple dates & jurisdictions.
    for as_of in SNAPSHOT_DATES:
        for juris_name in ids["juris"].keys():
            # Skip the material rows we already inserted for 2016
            if as_of == KEY_DATE and juris_name in MATERIAL_NOL_2016:
                continue
            # Plausible but irrelevant amounts
            cur.execute(
                "INSERT INTO nol_carryforwards (jurisdiction_id, as_of_date, expiration, amount_millions) VALUES (?, ?, ?, ?);",
                (
                    ids["juris"][juris_name],
                    as_of,
                    random.choice(["Indefinite", "2020-2035", "Various"]),
                    random_amount(),
                ),
            )
    conn.commit()


def populate_credit_data(conn: sqlite3.Connection, ids: Dict[str, Dict[str, int]]):
    cur = conn.cursor()

    # Insert material credit rows for 2016
    for (ctype_name, juris_name), amt in MATERIAL_CREDITS_2016.items():
        cur.execute(
            """INSERT INTO tax_credit_carryforwards
                    (credit_type_id, jurisdiction_id, as_of_date, amount_millions)
                 VALUES (?, ?, ?, ?);""",
            (
                ids["credit"][ctype_name],
                ids["juris"][juris_name],
                KEY_DATE,
                amt,
            ),
        )

    # Noise credits for every snapshot & jurisdiction
    for as_of in SNAPSHOT_DATES:
        for juris_name in ids["juris"].keys():
            for ctype_name in ids["credit"].keys():
                # Skip historic 2016 material credit rows
                if (
                    as_of == KEY_DATE
                    and (ctype_name, juris_name) in MATERIAL_CREDITS_2016
                ):
                    continue
                # Generate smaller numbers for credits to stay plausible
                cur.execute(
                    "INSERT INTO tax_credit_carryforwards (credit_type_id, jurisdiction_id, as_of_date, amount_millions) VALUES (?, ?, ?, ?);",
                    (
                        ids["credit"][ctype_name],
                        ids["juris"][juris_name],
                        as_of,
                        round(random.uniform(0.1, 35.0), 1),
                    ),
                )
    conn.commit()

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create/overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Ensure we start from a clean slate

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        ids = seed_master_data(conn)
        populate_nol_data(conn, ids)
        populate_credit_data(conn, ids)

    print(f"Augmented synthetic database successfully generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
