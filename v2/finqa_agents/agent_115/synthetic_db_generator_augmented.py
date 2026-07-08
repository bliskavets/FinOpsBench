import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic Finance DB (Augmented version)
# ---------------------------------------------------------------------------
# This script creates a richer SQLite database that still contains the
# information required to compute the ratio of recognised charges for 2005 and
# 2004 related to the revision of vesting & exercise terms for terminated
# employees, but now embeds that information into a more complex schema with
# additional, potentially distracting data.
#
# Schema
# ======
# 1. modifications (
#        mod_id      INTEGER PRIMARY KEY,
#        description TEXT NOT NULL
#    )
#
# 2. modification_charges (
#        mod_id         INTEGER,
#        fiscal_year    INTEGER,
#        amount_million REAL,
#        currency       TEXT DEFAULT 'USD',
#        PRIMARY KEY (mod_id, fiscal_year),
#        FOREIGN KEY (mod_id) REFERENCES modifications (mod_id)
#    )
#
# 3. misc_expenses  -- an entirely irrelevant table to increase noise
#    (
#        expense_id INTEGER PRIMARY KEY,
#        department TEXT,
#        fiscal_year INTEGER,
#        amount_million REAL
#    )
###############################################################################


MAIN_DB = "synthetic_finance.db"


def _create_schema(cur: sqlite3.Cursor):
    """Create tables for the augmented schema."""
    # --- core tables ---
    cur.execute(
        """
        CREATE TABLE modifications (
            mod_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE modification_charges (
            mod_id INTEGER,
            fiscal_year INTEGER,
            amount_million REAL,
            currency TEXT DEFAULT 'USD',
            PRIMARY KEY (mod_id, fiscal_year),
            FOREIGN KEY (mod_id) REFERENCES modifications(mod_id)
        );
        """
    )

    # --- decoy / noise table ---
    cur.execute(
        """
        CREATE TABLE misc_expenses (
            expense_id INTEGER PRIMARY KEY,
            department TEXT,
            fiscal_year INTEGER,
            amount_million REAL
        );
        """
    )


def _populate_core_data(cur: sqlite3.Cursor):
    """Insert authoritative rows as well as distracting rows."""
    # --------------- modifications ---------------
    modifications_rows: List[Tuple[int, str]] = [
        # The *relevant* modification category
        (1, "Revision of vesting and exercise terms for terminated employees"),

        # Distractors
        (2, "Write-off of obsolete equipment"),
        (3, "Headquarters relocation expenses"),
        (4, "One-time severance for European operations"),
    ]
    cur.executemany(
        "INSERT INTO modifications (mod_id, description) VALUES (?, ?);",
        modifications_rows,
    )

    # --------------- modification_charges ---------------
    modification_charges_rows: List[Tuple[int, int, float, str]] = [
        # Relevant data (mod_id 1)
        (1, 2005, 7.0, "USD"),
        (1, 2004, 3.0, "USD"),
        (1, 2003, 2.3, "USD"),

        # Irrelevant / noise data
        (2, 2005, 1.2, "USD"),
        (2, 2004, 4.1, "USD"),
        (3, 2005, 0.5, "USD"),
        (3, 2004, 0.7, "USD"),
        (4, 2005, 9.9, "USD"),
    ]
    cur.executemany(
        """
        INSERT INTO modification_charges (mod_id, fiscal_year, amount_million, currency)
        VALUES (?, ?, ?, ?);
        """,
        modification_charges_rows,
    )

    # --------------- misc_expenses (completely unrelated) ---------------
    misc_rows: List[Tuple[int, str, int, float]] = [
        (1, "IT", 2005, 12.4),
        (2, "HR", 2004, 3.2),
        (3, "Marketing", 2005, 8.1),
        (4, "R&D", 2003, 15.0),
    ]
    cur.executemany(
        "INSERT INTO misc_expenses (expense_id, department, fiscal_year, amount_million) VALUES (?, ?, ?, ?);",
        misc_rows,
    )


def generate_augmented_db(db_path: str = MAIN_DB):
    """Create (or overwrite) the SQLite DB and populate it with augmented data."""
    # Remove existing DB to start fresh for reproducibility
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_core_data(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI Entrypoint
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=MAIN_DB,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
