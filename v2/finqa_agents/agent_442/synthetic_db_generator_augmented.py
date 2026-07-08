import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a **richer** SQLite schema that represents various kinds of
corporate obligations over multiple years.  It purposefully decomposes the
information needed to answer our target question (total *financing* obligation
for year 2017) into multiple related tables while also injecting plenty of
irrelevant / potentially-confusing rows.

Schema
======
1. Years
   id              INTEGER PRIMARY KEY
   calendar_year   INTEGER UNIQUE NOT NULL        -- e.g. 2017
   alias           TEXT                           -- textual alias ("FY17", etc.)

2. ObligationTypes
   id              INTEGER PRIMARY KEY
   name            TEXT UNIQUE NOT NULL           -- e.g. "Financing Obligation"
   description     TEXT

3. ObligationsHeader
   id              INTEGER PRIMARY KEY
   year_id         INTEGER NOT NULL              REFERENCES Years(id)
   type_id         INTEGER NOT NULL              REFERENCES ObligationTypes(id)
   total_million   REAL NOT NULL                 -- *may* be redundant

4. ObligationBreakdown
   id              INTEGER PRIMARY KEY
   header_id       INTEGER NOT NULL              REFERENCES ObligationsHeader(id)
   component_type  TEXT NOT NULL                 -- "short_term", "long_term", etc.
   amount_million  REAL NOT NULL

With this layout an agent must:
  • resolve the (possibly miss-typed) calendar year 2107 → 2017,
  • find the matching obligation-type row,
  • look up its header id,
  • retrieve (at least) the short- & long-term components from the breakdown,
  • sum those to obtain the correct total (39.6).

To make the environment harder, we seed many distraction rows: additional
obligation types ("Operating Lease", "Pension Liability", …) and years (2015–
2020).  Some include *partial* breakdowns or mismatched totals on purpose.  Only
one combination – Financing Obligation, year 2017 – contains a *consistent*
breakdown of 1.9 + 37.7 = 39.6.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS Years (
            id             INTEGER PRIMARY KEY,
            calendar_year  INTEGER UNIQUE NOT NULL,
            alias          TEXT
        );

        CREATE TABLE IF NOT EXISTS ObligationTypes (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS ObligationsHeader (
            id            INTEGER PRIMARY KEY,
            year_id       INTEGER NOT NULL REFERENCES Years(id),
            type_id       INTEGER NOT NULL REFERENCES ObligationTypes(id),
            total_million REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ObligationBreakdown (
            id             INTEGER PRIMARY KEY,
            header_id      INTEGER NOT NULL REFERENCES ObligationsHeader(id),
            component_type TEXT NOT NULL,
            amount_million REAL NOT NULL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Helper functions for seeding
# ---------------------------------------------------------------------------

def _insert_years(conn: sqlite3.Connection) -> None:
    years: List[Tuple[int, str]] = [
        (2015, "FY15"),
        (2016, "FY16"),
        (2017, "FY17"),
        (2018, "FY18"),
        (2019, "FY19"),
        (2020, "FY20"),
    ]
    conn.executemany("INSERT OR IGNORE INTO Years (calendar_year, alias) VALUES (?, ?);", years)


def _insert_obligation_types(conn: sqlite3.Connection) -> None:
    types = [
        ("Financing Obligation", "Build-to-suit lease financing liability"),
        ("Operating Lease", "Non-cancelable operating leases"),
        ("Pension Liability", "Defined benefit pension"),
        ("Asset Retirement", "ARO – decommissioning"),
    ]
    conn.executemany("INSERT OR IGNORE INTO ObligationTypes (name, description) VALUES (?, ?);", types)


def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM Years WHERE calendar_year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in Years table.")
    return row[0]


def _get_type_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM ObligationTypes WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Obligation type '{name}' not found.")
    return row[0]


def _insert_obligations(conn: sqlite3.Connection) -> None:
    # Convenience lambdas
    y = lambda yr: _get_year_id(conn, yr)
    t = lambda name: _get_type_id(conn, name)

    headers: List[Tuple[int, int, float]] = [
        # Financing Obligation – the row that matters for our answer
        (y(2017), t("Financing Obligation"), 39.6),

        # Distractor rows ----------------------------------------------------
        (y(2016), t("Financing Obligation"), 41.2),
        (y(2015), t("Financing Obligation"), 42.5),
        (y(2018), t("Financing Obligation"), 38.1),  # lower after repayment

        (y(2017), t("Operating Lease"), 51.004),  # table in the prompt but irrelevant
        (y(2017), t("Pension Liability"), 12.3),
        (y(2019), t("Operating Lease"), 47.2),
    ]

    conn.executemany(
        "INSERT INTO ObligationsHeader (year_id, type_id, total_million) VALUES (?, ?, ?);",
        headers,
    )

    # Retrieve auto-generated header IDs to populate breakdowns
    cur = conn.execute("SELECT id, year_id, type_id FROM ObligationsHeader;")
    header_rows = cur.fetchall()

    breakdown_records: List[Tuple[int, str, float]] = []

    for header_id, year_id, type_id in header_rows:
        # Fetch actual year & type strings for logic
        year = conn.execute("SELECT calendar_year FROM Years WHERE id = ?;", (year_id,)).fetchone()[0]
        type_name = conn.execute("SELECT name FROM ObligationTypes WHERE id = ?;", (type_id,)).fetchone()[0]

        if type_name == "Financing Obligation" and year == 2017:
            # Correct detailed split: 1.9 + 37.7 = 39.6
            breakdown_records.extend([
                (header_id, "short_term", 1.9),
                (header_id, "long_term", 37.7),
            ])
        elif type_name == "Financing Obligation":
            # Plausible but different splits for other years
            if year == 2016:
                breakdown_records.extend([
                    (header_id, "short_term", 2.0),
                    (header_id, "long_term", 39.2),
                ])
            elif year == 2015:
                breakdown_records.extend([
                    (header_id, "short_term", 2.1),
                    (header_id, "long_term", 40.4),
                ])
            else:  # 2018, etc.
                breakdown_records.extend([
                    (header_id, "short_term", 1.5),
                    (header_id, "long_term", 36.6),
                ])
        else:
            # For other obligation types we can insert *different* component
            # taxonomy to confuse things.
            breakdown_records.extend([
                (header_id, "base_rent", 45.0),
                (header_id, "escalations", 6.004),
            ])

    conn.executemany(
        "INSERT INTO ObligationBreakdown (header_id, component_type, amount_million) VALUES (?, ?, ?);",
        breakdown_records,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with multiple tables and distractor data.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = sqlite3.connect(db_path)

    # Recreate from scratch for idempotency
    conn.executescript("DROP TABLE IF EXISTS ObligationBreakdown;"
                       "DROP TABLE IF EXISTS ObligationsHeader;"
                       "DROP TABLE IF EXISTS ObligationTypes;"
                       "DROP TABLE IF EXISTS Years;")

    create_schema(conn)
    _insert_years(conn)
    _insert_obligation_types(conn)
    _insert_obligations(conn)

    conn.close()
    print(f"Augmented synthetic finance DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
