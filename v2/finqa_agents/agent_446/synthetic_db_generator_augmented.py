import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** version of the synthetic-database generator adds
structural as well as data-level complexity compared with the initial
(simple) generator created in step 2.

Schema overview (all amounts are *thousands of USD*):

1. fiscal_years
   ├─ year INTEGER PRIMARY KEY            -- e.g. 2011

2. tax_component_signs                    -- normalises arithmetic sign
   ├─ component_name TEXT PRIMARY KEY
   ├─ effect_sign  INTEGER NOT NULL       -- +1 for increases, ‑1 for decreases, 0 ≙ pre/post totals

3. unrecognized_tax_components           -- granular line-items per year
   ├─ id            INTEGER PRIMARY KEY AUTOINCREMENT
   ├─ year          INTEGER  NOT NULL     REFERENCES fiscal_years(year)
   ├─ component_name TEXT   NOT NULL      REFERENCES tax_component_signs(component_name)
   ├─ amount        INTEGER  NOT NULL     -- **always stored as a POSITIVE number**

Rationale for extra complexity
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
•  Balances are no longer stored directly in a dedicated table; instead, the
   **ending balance must be *derived*** (or looked-up if the agent finds the
   convenience component that duplicates it).
•  A sign-lookup table is introduced so an agent has to join / reason about
   whether to add or subtract each component.
•  Additional *decoy years* (2009, 2012) and *irrelevant components* ("other
   adjustments") are inserted to enlarge the search space.

Despite the added noise, the correct answer is still reachable through
multiple paths.  For instance:
    1. get_beginning_component(2011)
    2. get_all_component_amounts(2011)  → reconstruct ending balance
    3. compute_percentage_change(...)

"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Data to be inserted – kept as pure Python structures for readability
# ---------------------------------------------------------------------------

SIGN_ROWS: List[Tuple[str, int]] = [
    ("beginning balance", 0),
    ("gross increases prior year tax positions", +1),
    ("gross decreases prior year tax positions", -1),
    ("gross increases current year tax positions", +1),
    ("settlements with taxing authorities", -1),
    ("lapse of statute of limitations", -1),
    ("foreign exchange gains and losses", -1),
    ("other adjustments", +1),             # decoy component
    ("ending balance", 0),                 # convenience / shortcut, still 0-sign
]

# Core numeric data for each year (amounts in thousands, *signless*)
YEAR_COMPONENT_DATA = {
    2011: {
        "beginning balance": 156_925,
        "gross increases prior year tax positions": 11_901,
        "gross decreases prior year tax positions": 4_154,
        "gross increases current year tax positions": 32_420,
        "settlements with taxing authorities": 29_101,
        "lapse of statute of limitations": 3_825,
        "foreign exchange gains and losses": 559,
        # Decoy row for complexity
        "other adjustments": 7_777,
        # Duplicated explicit ending balance (still correct)
        "ending balance": 163_607,
    },
    2010: {
        "beginning balance": 218_040,
        "gross increases prior year tax positions": 9_580,
        "gross decreases prior year tax positions": 7_104,
        "gross increases current year tax positions": 15_108,
        "settlements with taxing authorities": 70_484,
        "lapse of statute of limitations": 7_896,
        "foreign exchange gains and losses": 319,
        "ending balance": 156_925,
    },
    # Extra noise years -----------------------------------------------------
    2012: {
        "beginning balance": 163_607,
        "other adjustments": 12_345,
        "ending balance": 170_000,
    },
    2009: {
        "beginning balance": 180_000,
        "ending balance": 210_000,
    },
}

# ---------------------------------------------------------------------------
# Helper / main functions
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""

    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE tax_component_signs (
            component_name TEXT PRIMARY KEY,
            effect_sign    INTEGER NOT NULL
        );

        CREATE TABLE unrecognized_tax_components (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL,
            component_name TEXT    NOT NULL,
            amount         INTEGER NOT NULL,
            FOREIGN KEY (year)                REFERENCES fiscal_years(year),
            FOREIGN KEY (component_name)      REFERENCES tax_component_signs(component_name)
        );
        """
    )


def insert_static_data(cur: sqlite3.Cursor):
    """Populate the lookup/sign table."""
    cur.executemany(
        "INSERT INTO tax_component_signs (component_name, effect_sign) VALUES (?, ?);",
        SIGN_ROWS,
    )


def insert_year_data(cur: sqlite3.Cursor):
    """Insert all components for each year as per YEAR_COMPONENT_DATA."""
    for year in YEAR_COMPONENT_DATA:
        # insert into fiscal_years
        cur.execute("INSERT INTO fiscal_years (year) VALUES (?);", (year,))

        for component_name, amount in YEAR_COMPONENT_DATA[year].items():
            cur.execute(
                """
                INSERT INTO unrecognized_tax_components (year, component_name, amount)
                VALUES (?, ?, ?);
                """,
                (year, component_name, amount),
            )


def generate_database(db_path: str = DEFAULT_DB_PATH):
    """(Re)create the augmented SQLite DB at *db_path*."""
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_static_data(cur)
    insert_year_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Destination file path for the generated SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database created at '{args.output}'.")
