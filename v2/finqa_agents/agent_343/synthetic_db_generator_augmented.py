import argparse
import sqlite3
from typing import List, Tuple

"""
This *augmented* synthetic-database generator builds a substantially richer
schema than the minimal version created in step-2.  The idea is to introduce
additional tables, indirections and distracting data so that an agent must
carry out several hops – resolving IDs, revisions, etc. – to obtain the values
that actually matter for the task (the expected volatilities for 2007-2009).

Schema (ER-style, simplified)
-----------------------------
1.  fiscal_years
        id          INTEGER PRIMARY KEY
        year        INTEGER UNIQUE            -- e.g. 2009
        commentary  TEXT                      -- some free-form text (noise)

2.  parameters
        id          INTEGER PRIMARY KEY
        name        TEXT UNIQUE               -- e.g. "expected volatility"
        category    TEXT                      -- e.g. "volatility", "rate"

3.  assumptions
        id              INTEGER PRIMARY KEY
        year_id         INTEGER NOT NULL      -- FK → fiscal_years(id)
        parameter_id    INTEGER NOT NULL      -- FK → parameters(id)
        revision        INTEGER NOT NULL      -- allows multiple revisions per year/parameter
        value           REAL NOT NULL         -- numeric value (percentage etc.)
        created_at      TEXT                  -- ISO date string (not used, just noise)

   Unique constraint on (year_id, parameter_id, revision)

The table **assumptions** can therefore hold *several* revisions for the same
parameter/year combination, which forces an agent to request "what is the
latest revision?" instead of naïvely taking the first row it finds.

Populated data
--------------
•   We insert **two revisions** for the three years 2007-2009 for *expected
    volatility*:
        – revision 1 : outdated numbers (distractors)
        – revision 2 : the correct numbers 39.8 / 45.2 / 67.2
    Only *revision 2* is the authoritative figure.

•   For extra noise we add:
        – expected volatility for the years 2010-2012 (single revision)
        – several *other* parameters (risk-free rate, dividend yield, etc.)
          for all years 2007-2012, single revision

The correct answer (range 27.4) is therefore still obtainable but requires:
   year name → year_id → parameter name → parameter_id → latest revision rows
   → extract values for 2007-2009 → compute range.
"""

# ------------------ data to be inserted ------------------
_EXPECTED_VOLATILITIES: List[Tuple[int, float]] = [
    (2007, 39.8),
    (2008, 45.2),
    (2009, 67.2),
]

_OUTDATED_VOLATILITIES: List[Tuple[int, float]] = [
    (2007, 35.0),
    (2008, 41.0),
    (2009, 60.0),
]

_EXTRA_VOLATILITIES: List[Tuple[int, float]] = [
    (2010, 62.5),
    (2011, 59.1),
    (2012, 65.3),
]

_OTHER_PARAMETERS: List[str] = [
    "risk-free interest rate",
    "expected life (years)",
    "dividend yield",
    "implied volatility",
]

# ------------------ helper functions ------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id          INTEGER PRIMARY KEY,
            year        INTEGER UNIQUE NOT NULL,
            commentary  TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS parameters (
            id       INTEGER PRIMARY KEY,
            name     TEXT UNIQUE NOT NULL,
            category TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assumptions (
            id            INTEGER PRIMARY KEY,
            year_id       INTEGER NOT NULL,
            parameter_id  INTEGER NOT NULL,
            revision      INTEGER NOT NULL,
            value         REAL NOT NULL,
            created_at    TEXT,
            UNIQUE (year_id, parameter_id, revision),
            FOREIGN KEY(year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(parameter_id) REFERENCES parameters(id)
        );
        """
    )
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    """Insert fiscal years and parameter catalogues into their tables."""
    cur = conn.cursor()

    # Fiscal years 2007-2012 inclusive.
    for yr in range(2007, 2013):
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years (year, commentary) VALUES (?, ?);",
            (yr, f"Synthetic commentary for FY{yr}"),
        )

    # Parameter catalogue entries.
    param_entries = [
        ("expected volatility", "volatility"),
        ("implied volatility", "volatility"),
        ("risk-free interest rate", "rate"),
        ("expected life (years)", "assumption"),
        ("dividend yield", "assumption"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO parameters (name, category) VALUES (?, ?);",
        param_entries,
    )

    conn.commit()


def _get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in fiscal_years table")
    return row[0]


def _get_param_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM parameters WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Parameter '{name}' missing from parameters table")
    return row[0]


def insert_assumption_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Fetch required foreign keys once.
    exp_vol_id = _get_param_id(cur, "expected volatility")
    imp_vol_id = _get_param_id(cur, "implied volatility")

    # 1) Outdated revision 1 for 2007-2009 (distractor values)
    for year, val in _OUTDATED_VOLATILITIES:
        cur.execute(
            "INSERT OR REPLACE INTO assumptions (year_id, parameter_id, revision, value, created_at) "
            "VALUES (?, ?, ?, ?, date('now'));",
            (_get_year_id(cur, year), exp_vol_id, 1, val),
        )

    # 2) Authoritative revision 2 for 2007-2009 (correct values)
    for year, val in _EXPECTED_VOLATILITIES:
        cur.execute(
            "INSERT OR REPLACE INTO assumptions (year_id, parameter_id, revision, value, created_at) "
            "VALUES (?, ?, ?, ?, date('now'));",
            (_get_year_id(cur, year), exp_vol_id, 2, val),
        )

    # 3) Extra years 2010-2012 (single revision)
    for year, val in _EXTRA_VOLATILITIES:
        cur.execute(
            "INSERT OR REPLACE INTO assumptions (year_id, parameter_id, revision, value, created_at) "
            "VALUES (?, ?, ?, ?, date('now'));",
            (_get_year_id(cur, year), exp_vol_id, 1, val),
        )

    # 4) Populate other parameters with dummy values for 2007-2012
    import random

    for other_param in _OTHER_PARAMETERS:
        pid = _get_param_id(cur, other_param)
        for year in range(2007, 2013):
            # one revision only
            dummy_val = round(random.uniform(0.0, 10.0), 4)
            cur.execute(
                "INSERT OR IGNORE INTO assumptions (year_id, parameter_id, revision, value, created_at) "
                "VALUES (?, ?, 1, ?, date('now'));",
                (_get_year_id(cur, year), pid, dummy_val),
            )

    conn.commit()


# ------------------ main entry-point ------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB that will be generated (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_reference_data(conn)
        insert_assumption_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()