import argparse
import sqlite3

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite schema than the minimal version.  
The goal is to add indirection layers and extra (irrelevant) rows so that an
agent must follow a longer reasoning chain to obtain the two numeric values
needed to answer the task:

    – minimum lease payment for 2022 (in thousands of dollars)
    – present value of net minimum lease payments (in thousands of dollars)

Schema (Augmented)
===================
1. contracts
   • contract_id INTEGER PRIMARY KEY
   • contract_name TEXT UNIQUE NOT NULL          -- e.g. "Grand Gulf Sale & Leaseback"
   • lessee TEXT                                  -- arbitrary metadata
   • start_year INTEGER
   • end_year   INTEGER

2. lease_payments_schedule
   • id INTEGER PRIMARY KEY
   • contract_id INTEGER NOT NULL REFERENCES contracts(contract_id)
   • year_label TEXT NOT NULL                     -- "2018", "years thereafter", etc.
   • amount_thousands INTEGER NOT NULL            -- stored in *thousands* of dollars

3. lease_present_values
   • contract_id INTEGER PRIMARY KEY REFERENCES contracts(contract_id)
   • present_value_thousands INTEGER NOT NULL
   • implicit_rate REAL                           -- not used for the answer but adds noise

4. interest_components   (DEC0Y – NOT NEEDED)
   • id INTEGER PRIMARY KEY
   • contract_id INTEGER REFERENCES contracts(contract_id)
   • year_label TEXT
   • interest_component_thousands INTEGER

The database will contain **two** contracts:
   1) Grand Gulf Sale & Leaseback   ← the *relevant* contract
   2) River Bend Lease              ← a distractor contract

Both contracts have payment schedules covering 2018-2022 plus an aggregated
"years thereafter" row.  Only the numbers for contract 1 match the snippet in
the original scenario.
"""

# ---------------------------------------------------------------------------
# Data to populate the augmented database
# ---------------------------------------------------------------------------

CONTRACT_ROWS = [
    (
        1,
        "Grand Gulf Sale & Leaseback",  # relevant
        "System Energy Resources, Inc.",
        2018,
        2044,
    ),
    (
        2,
        "River Bend Lease",  # decoy
        "Entergy Louisiana, LLC",
        2018,
        2044,
    ),
]

# Payment schedule for the *relevant* contract (matches original table)
LEASE_PAYMENTS_RELEVANT = [
    (1, "2018", 17188),
    (1, "2019", 17188),
    (1, "2020", 17188),
    (1, "2021", 17188),
    (1, "2022", 17188),
    (1, "years thereafter", 240625),
    (1, "total", 326565),
]

# Slightly different numbers for the decoy contract
LEASE_PAYMENTS_DECOY = [
    (2, "2018", 20000),
    (2, "2019", 20000),
    (2, "2020", 20000),
    (2, "2021", 20000),
    (2, "2022", 20000),
    (2, "years thereafter", 250000),
    (2, "total", 350000),
]

LEASE_PRESENT_VALUES = [
    (1, 34356, 5.13),   # contract 1 — PV from snippet
    (2, 50000, 5.25),   # contract 2 — irrelevant
]

# We will also create a few (unused) interest component rows to increase noise.
INTEREST_COMPONENT_ROWS = [
    (1, "2018", 9000),
    (1, "2019", 8500),
    (2, "2018", 11000),
]

# ---------------------------------------------------------------------------


def build_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign-key constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # -------------------------------------------------------------------
    # Create tables
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contracts (
            contract_id INTEGER PRIMARY KEY,
            contract_name TEXT UNIQUE NOT NULL,
            lessee TEXT,
            start_year INTEGER,
            end_year INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payments_schedule (
            id INTEGER PRIMARY KEY,
            contract_id INTEGER NOT NULL,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_present_values (
            contract_id INTEGER PRIMARY KEY,
            present_value_thousands INTEGER NOT NULL,
            implicit_rate REAL,
            FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_components (
            id INTEGER PRIMARY KEY,
            contract_id INTEGER NOT NULL,
            year_label TEXT,
            interest_component_thousands INTEGER,
            FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Populate tables
    # -------------------------------------------------------------------
    cur.executemany(
        "INSERT OR REPLACE INTO contracts (contract_id, contract_name, lessee, start_year, end_year) VALUES (?, ?, ?, ?, ?);",
        CONTRACT_ROWS,
    )

    cur.executemany(
        "INSERT INTO lease_payments_schedule (contract_id, year_label, amount_thousands) VALUES (?, ?, ?);",
        LEASE_PAYMENTS_RELEVANT + LEASE_PAYMENTS_DECOY,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO lease_present_values (contract_id, present_value_thousands, implicit_rate) VALUES (?, ?, ?);",
        LEASE_PRESENT_VALUES,
    )

    cur.executemany(
        "INSERT INTO interest_components (contract_id, year_label, interest_component_thousands) VALUES (?, ?, ?);",
        INTEREST_COMPONENT_ROWS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to write the SQLite database."
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
