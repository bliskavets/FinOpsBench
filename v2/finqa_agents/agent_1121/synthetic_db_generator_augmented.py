import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator creates a richer SQLite schema than the minimal
version.  The information needed to answer the target question – the growth
rate of scheduled debt maturities from 2008 to 2009 – is still present, but it
now lives inside a more elaborate structure that also carries distractor data.

Schema Overview
===============
1. financial_statement_sections
   id   INTEGER  PK
   name TEXT      Name of the foot-note / statement section (e.g., "Debt Maturities")

2. maturity_schedule
   id          INTEGER  PK
   section_id  INTEGER  FK -> financial_statement_sections(id)
   year        INTEGER  Calendar year to which the maturity amount applies
   amount      INTEGER  Amount *as-reported* in the statement (raw number)
   unit        TEXT     Unit in which the amount is expressed ("USD", "USD_thousands", etc.)
   
   Only the rows belonging to the "Debt Maturities" section are relevant for
   the correct answer, but additional rows from other sections are inserted as
   noise.

3. unit_multipliers  (helps convert heterogeneous units into plain dollars)
   unit        TEXT PK   (same strings as stored in maturity_schedule.unit)
   multiplier  INTEGER   Factor by which the stored amount must be multiplied
                         to obtain *dollars*.  For example, USD_thousands -> 1000.

The correct path to the answer is now:
   financial_statement_sections  ->  maturity_schedule  ->  unit_multipliers.

The ratio of the 2009 amount to the 2008 amount is unchanged, so the growth
rate (214 %) remains the same even after scaling, but an agent must still
navigate through the extra joins.
"""

################################################################################
# Helpers
################################################################################

SECTIONS = {
    "Debt Maturities": 1,
    "Capital Leases": 2,
    "Interest Rate Swaps": 3,
}

# Amounts for the *Debt Maturities* section (taken from the scenario).
DEBT_MATURITIES_ROWS = [
    (2006, 150_000),
    (2007, 170_000),
    (2008, 193_101),
    (2009, 605_762),
    (2010, 282_138),
    (2011, 303_191),
    (2012, 527_221),
    (2013, 400_000),  # noise
    (2014, 380_000),  # noise
]

# Distractor data for other sections (numbers are arbitrary)
CAPITAL_LEASE_ROWS = [
    (2008, 5_000),
    (2009, 5_200),
    (2010, 5_500),
]

INTEREST_SWAP_ROWS = [
    (2008, -1_200),
    (2009, -900),
]

UNIT_MULTIPLIERS_ROWS = [
    ("USD", 1),
    ("USD_thousands", 1_000),
]

################################################################################
# Database creation / seeding logic
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS financial_statement_sections (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS maturity_schedule (
            id         INTEGER PRIMARY KEY,
            section_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount     INTEGER NOT NULL,
            unit       TEXT NOT NULL,
            FOREIGN KEY (section_id) REFERENCES financial_statement_sections(id)
        );

        CREATE TABLE IF NOT EXISTS unit_multipliers (
            unit        TEXT PRIMARY KEY,
            multiplier  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Insert sections
    for name, _id in SECTIONS.items():
        cur.execute(
            "INSERT OR IGNORE INTO financial_statement_sections(id, name) VALUES(?, ?);",
            (_id, name),
        )

    # 2) Insert unit multipliers
    cur.executemany(
        "INSERT OR IGNORE INTO unit_multipliers(unit, multiplier) VALUES(?, ?);",
        UNIT_MULTIPLIERS_ROWS,
    )

    # 3) Insert rows for each section (store numbers in raw *USD* for realism)
    debt_rows = [
        (SECTIONS["Debt Maturities"], year, amt, "USD") for year, amt in DEBT_MATURITIES_ROWS
    ]

    capital_lease_rows = [
        (SECTIONS["Capital Leases"], year, amt, "USD") for year, amt in CAPITAL_LEASE_ROWS
    ]

    interest_swap_rows = [
        (SECTIONS["Interest Rate Swaps"], year, amt, "USD") for year, amt in INTEREST_SWAP_ROWS
    ]

    all_rows = debt_rows + capital_lease_rows + interest_swap_rows

    cur.executemany(
        """
        INSERT INTO maturity_schedule(section_id, year, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        all_rows,
    )

    conn.commit()

################################################################################
# Entry-point
################################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh every time to avoid duplicate seeding

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
