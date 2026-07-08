"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a **richer** SQLite database than the one produced in step-2.  The
schema deliberately splits the information into multiple related tables so
that an agent must traverse/compose several pieces of data (through the tools
we will provide later) to obtain the final answer.

Schema (v2 – augmented):
    1. years
        year                INTEGER PRIMARY KEY
        fiscal_year_end     TEXT            -- ISO date-string (always 31-12-YYYY)
        notes               TEXT            -- free-form distractor

    2. tax_benefit_balances
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        year                INTEGER         -- FK → years(year)
        stage               TEXT            -- e.g. "balance_at_january_1", "balance_at_december_31"
        amount_millions     INTEGER         -- absolute value, in millions USD

    3. tax_benefit_transactions   -- movements during a year
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        year                INTEGER         -- FK → years(year)
        txn_type            TEXT            -- 'additions_cy', 'additions_py', etc.
        signed_amount       INTEGER         -- positive / negative impact on balance

Only the data needed for the target question (plus sizeable distractors) are
inserted, but the answer (change between 2007 & 2008  year-end balances) is
still fully recoverable.
"""

import argparse
import sqlite3
from datetime import date

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop existing tables to keep the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS tax_benefit_transactions;
        DROP TABLE IF EXISTS tax_benefit_balances;
        DROP TABLE IF EXISTS years;
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY,
            fiscal_year_end TEXT NOT NULL,
            notes TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_benefit_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            stage TEXT NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(year) REFERENCES years(year)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_benefit_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            txn_type TEXT NOT NULL,
            signed_amount INTEGER NOT NULL,
            FOREIGN KEY(year) REFERENCES years(year)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the multi-table data derived from the scenario."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) years – include a couple of extra, completely irrelevant years
    # ------------------------------------------------------------------
    extra_years = [2005, 2006, 2010]  # distractors
    for yr in [2005, 2006, 2007, 2008, 2009, 2010]:
        cur.execute(
            "INSERT INTO years (year, fiscal_year_end, notes) VALUES (?, ?, ?)",
            (
                yr,
                date(yr, 12, 31).isoformat(),
                "Synthetic note for year {}".format(yr),
            ),
        )

    # ------------------------------------------------------------------
    # 2) tax_benefit_balances – january 1 and december 31 balances
    #     Values from scenario (absolute amounts, in millions USD):
    #         2007 Jan-1  : 919   | Dec-31 : 794
    #         2008 Jan-1  : 794   | Dec-31 : 435
    #         2009 Jan-1  : 435   | Dec-31 : 308
    # ------------------------------------------------------------------
    balance_rows = [
        # year, stage, amount
        (2007, "balance_at_january_1", 919),
        (2007, "balance_at_december_31", 794),
        (2008, "balance_at_january_1", 794),
        (2008, "balance_at_december_31", 435),
        (2009, "balance_at_january_1", 435),
        (2009, "balance_at_december_31", 308),
        # distractors – unrelated stages / years
        (2006, "balance_at_december_31", 1000),
        (2005, "balance_at_december_31", 1100),
        (2010, "balance_at_january_1", 300),
    ]
    cur.executemany(
        "INSERT INTO tax_benefit_balances (year, stage, amount_millions) VALUES (?, ?, ?)",
        balance_rows,
    )

    # ------------------------------------------------------------------
    # 3) tax_benefit_transactions (signed movements).  Only partially
    #    relevant to the answer but useful for potential alternative paths.
    # ------------------------------------------------------------------
    txn_rows = [
        # year, txn_type, signed_amount (- for increases, + for reductions)
        (2007, "additions_cy", -12),
        (2007, "additions_py", -30),
        (2007, "reductions_py", 74),
        (2007, "settlements", 112),
        (2007, "expiration", 5),
        (2007, "currency_translation", -24),

        (2008, "additions_cy", -14),
        (2008, "additions_py", -66),
        (2008, "reductions_py", 67),
        (2008, "settlements", 352),
        (2008, "expiration", 3),
        (2008, "currency_translation", 17),

        (2009, "additions_cy", -28),
        (2009, "additions_py", -82),
        (2009, "reductions_py", 72),
        (2009, "settlements", 174),
        (2009, "expiration", 2),
        (2009, "currency_translation", -11),
        # A few random irrelevant rows
        (2005, "settlements", 50),
        (2010, "additions_cy", -20),
    ]
    cur.executemany(
        "INSERT INTO tax_benefit_transactions (year, txn_type, signed_amount) VALUES (?, ?, ?)",
        txn_rows,
    )

    conn.commit()


def generate_database(path: str):
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB (v2)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
