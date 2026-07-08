import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database that still contains the facts necessary to
solve the pension-obligation question, but hides them behind a more realistic
(relational) schema and additional distracting data.

Schema (ER-style overview)
==========================
COUNTRIES (country_code PK, name)
    1 ──> *
PLANS     (plan_id PK, country_code FK→COUNTRIES.country_code, plan_name)
    1 ──> *
MEASUREMENTS (measurement_id PK, plan_id FK→PLANS.plan_id,
                             type_id FK→OBLIGATION_TYPES.type_id,
                             year, amount_million, notes)
OBLIGATION_TYPES (type_id PK, code, description)

Only four rows (plan="German Pension Plan" & codes "ABO"/"PBO" for 2015 & 2016)
are strictly required for the task at hand.  Additional *decoy* data are
inserted for other countries, plans, years and obligation types so that an
LLM-agent has to identify the correct join path instead of stumbling upon a
single obvious row.
"""

###############################################################################
# DDL                                                                        #
###############################################################################

DDL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS measurements;
DROP TABLE IF EXISTS plans;
DROP TABLE IF EXISTS obligation_types;
DROP TABLE IF EXISTS countries;

CREATE TABLE countries (
    country_code TEXT PRIMARY KEY,
    name         TEXT NOT NULL UNIQUE
);

CREATE TABLE plans (
    plan_id      INTEGER PRIMARY KEY,
    country_code TEXT NOT NULL,
    plan_name    TEXT NOT NULL,
    FOREIGN KEY (country_code) REFERENCES countries(country_code)
);

CREATE TABLE obligation_types (
    type_id     INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,   -- e.g. "ABO", "PBO"
    description TEXT
);

CREATE TABLE measurements (
    measurement_id INTEGER PRIMARY KEY,
    plan_id        INTEGER NOT NULL,
    type_id        INTEGER NOT NULL,
    year           INTEGER NOT NULL,
    amount_million INTEGER NOT NULL,
    notes          TEXT,
    FOREIGN KEY (plan_id) REFERENCES plans(plan_id),
    FOREIGN KEY (type_id) REFERENCES obligation_types(type_id)
);
"""

###############################################################################
# Rows                                                                       #
###############################################################################

COUNTRIES = [
    ("DE", "Germany"),
    ("US", "United States"),
    ("FR", "France"),
]

PLANS = [
    # plan_id, country_code, plan_name
    (1, "DE", "German Pension Plan"),
    (2, "US", "US Pension Plan"),
    (3, "FR", "French Pension Plan"),
]

OBLIGATION_TYPES = [
    (1, "ABO", "Accumulated Benefit Obligation"),
    (2, "PBO", "Projected Benefit Obligation"),
    # decoy / irrelevant type to mislead an agent
    (3, "OBO", "Other Benefit Obligation"),
]

MEASUREMENTS = [
    # measurement_id, plan_id, type_id, year, amount_million, notes
    # --- GERMAN PLAN (facts we actually need) ------------------------------
    (1, 1, 1, 2015, 48, "Figure derived from 10-K footnote"),   # ABO 2015
    (2, 1, 2, 2015, 49, "Figure derived from 10-K footnote"),   # PBO 2015
    (3, 1, 1, 2016, 49, "ABO 2016"),
    (4, 1, 2, 2016, 50, "PBO 2016"),

    # --- Additional (decoy) measurements for other plans -------------------
    (5, 2, 1, 2015, 120, "ABO – US plan"),
    (6, 2, 2, 2015, 123, "PBO – US plan"),
    (7, 2, 1, 2016, 125, "ABO – US plan"),
    (8, 2, 2, 2016, 127, "PBO – US plan"),

    (9, 3, 1, 2015, 30, "ABO – French plan"),
    (10,3, 2, 2015, 33, "PBO – French plan"),
    (11,3, 3, 2015, 35, "OBO – French plan"),
]

###############################################################################
# Build routine                                                              #
###############################################################################

def build_db(path: Path):
    """Create the SQLite database at *path* (overwrite if it exists)."""
    if path.exists():
        path.unlink()

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        cur.executescript(DDL)

        cur.executemany(
            "INSERT INTO countries (country_code, name) VALUES (?, ?);",
            COUNTRIES,
        )
        cur.executemany(
            "INSERT INTO plans (plan_id, country_code, plan_name) VALUES (?, ?, ?);",
            PLANS,
        )
        cur.executemany(
            "INSERT INTO obligation_types (type_id, code, description) VALUES (?, ?, ?);",
            OBLIGATION_TYPES,
        )
        cur.executemany(
            """
            INSERT INTO measurements
                (measurement_id, plan_id, type_id, year, amount_million, notes)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            MEASUREMENTS,
        )
        conn.commit()

###############################################################################
# CLI entry point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create/overwrite",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
