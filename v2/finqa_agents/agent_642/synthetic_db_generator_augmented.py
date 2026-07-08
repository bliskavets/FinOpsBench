import argparse
import os
import sqlite3
import random
from datetime import datetime

"""
This *augmented* generator creates a considerably richer SQLite schema than the
minimal one used in the earlier steps.  The goal is to keep the correct answer
reachable—though via additional hops—while surrounding it with distracting but
plausible financial data.

Schema (augmented version)
──────────────────────────
1. notes
   - note_id      INTEGER PRIMARY KEY AUTOINCREMENT
   - note_name    TEXT            -- e.g. "LTSN-2007" (long-term subordinated)
   - note_type    TEXT            -- "long-term subordinated", "senior", etc.
   - seniority    TEXT            -- helper/categorical ("subordinated" / "senior")
   - currency     TEXT            -- ISO-4217 (USD, EUR, …)
   - issue_year   INTEGER         -- first year of issuance

2. yearly_interest_expenses
   - id               INTEGER PRIMARY KEY AUTOINCREMENT
   - note_id          INTEGER REFERENCES notes(note_id)
   - fiscal_year      INTEGER         -- calendar year (e.g. 2016)
   - expense_thousands INTEGER        -- thousands of USD (or relevant currency)

3. libor_history  (NOT needed for the question but adds noise)
   - id         INTEGER PRIMARY KEY AUTOINCREMENT
   - fixing_date TEXT     -- ISO date string
   - tenor       TEXT     -- e.g. "3M"
   - rate_pct    REAL

4. fx_rates  (additional noise)
   - id         INTEGER PRIMARY KEY AUTOINCREMENT
   - date       TEXT     -- ISO date
   - from_ccy   TEXT     -- e.g. "EUR"
   - to_ccy     TEXT     -- e.g. "USD"
   - rate       REAL

Only the *notes* and *yearly_interest_expenses* tables are actually necessary
for the answer; the rest are red herrings.
"""


###############################################################################
# Helper functions
###############################################################################

def create_tables(cursor):
    """Create all tables for the augmented schema."""
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS notes (
            note_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            note_name   TEXT NOT NULL,
            note_type   TEXT NOT NULL,
            seniority   TEXT NOT NULL,
            currency    TEXT NOT NULL DEFAULT 'USD',
            issue_year  INTEGER
        );

        CREATE TABLE IF NOT EXISTS yearly_interest_expenses (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            note_id            INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            expense_thousands  INTEGER NOT NULL,
            FOREIGN KEY (note_id) REFERENCES notes (note_id)
        );

        -- Added noise tables -------------------------------------------------
        CREATE TABLE IF NOT EXISTS libor_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fixing_date TEXT NOT NULL,
            tenor       TEXT NOT NULL,
            rate_pct    REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fx_rates (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            date      TEXT NOT NULL,
            from_ccy  TEXT NOT NULL,
            to_ccy    TEXT NOT NULL,
            rate      REAL NOT NULL
        );
        """
    )


def seed_core_data(cursor):
    """Insert deterministic core data required to compute the correct answer."""

    # 1) Insert the long-term subordinated note that is relevant
    cursor.execute(
        """
        INSERT INTO notes (note_name, note_type, seniority, currency, issue_year)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("LTSN-2007", "long-term subordinated", "subordinated", "USD", 2007),
    )
    ltsn_id = cursor.lastrowid

    # 2) Insert *other* notes that are irrelevant (noise)
    other_notes = [
        ("Senior-2044", "senior", "senior", "USD", 2014),
        ("Perp-Preferred", "preferred", "preferred", "USD", 2011),
        ("Euro-Bond-2030", "senior", "senior", "EUR", 2020),
    ]
    cursor.executemany(
        """
        INSERT INTO notes (note_name, note_type, seniority, currency, issue_year)
        VALUES (?, ?, ?, ?, ?)
        """,
        other_notes,
    )

    # 3) Insert interest-expense rows for 2014-2016 for the *relevant* note
    base_amount = 15749  # as given in original scenario (thousands USD)
    required_rows = [
        (ltsn_id, 2014, base_amount),
        (ltsn_id, 2015, base_amount),
        (ltsn_id, 2016, base_amount),
    ]
    cursor.executemany(
        """
        INSERT INTO yearly_interest_expenses (note_id, fiscal_year, expense_thousands)
        VALUES (?, ?, ?)
        """,
        required_rows,
    )

    # 4) Insert *distractor* expense rows for other notes / years
    all_other_note_ids = [row[0] for row in cursor.execute("SELECT note_id FROM notes WHERE note_id != ?", (ltsn_id,))]
    for note_id in all_other_note_ids:
        # Randomly create between 3 and 8 yearly records spanning 2010-2022
        years = random.sample(range(2010, 2023), k=random.randint(3, 8))
        rows = [
            (note_id, yr, random.randint(500, 25000))  # thousands in random range
            for yr in years
        ]
        cursor.executemany(
            "INSERT INTO yearly_interest_expenses (note_id, fiscal_year, expense_thousands) VALUES (?, ?, ?)",
            rows,
        )


def seed_noise_tables(cursor):
    """Populate LIBOR and FX tables with random—but plausible—data to distract models."""
    # 3-month LIBOR daily rates for a handful of dates
    sample_dates = [
        "2016-05-15",
        "2016-08-15",
        "2016-11-15",
        "2015-05-15",
        "2014-05-15",
    ]
    for d in sample_dates:
        cursor.execute(
            "INSERT INTO libor_history (fixing_date, tenor, rate_pct) VALUES (?, '3M', ?)",
            (d, round(random.uniform(0.2, 2.5), 3)),
        )

    # FX: EUR→USD spot rates on a few random dates
    fx_dates = [
        "2016-12-31",
        "2015-12-31",
        "2014-12-31",
        "2013-12-31",
    ]
    for d in fx_dates:
        cursor.execute(
            "INSERT INTO fx_rates (date, from_ccy, to_ccy, rate) VALUES (?, 'EUR', 'USD', ?)",
            (d, round(random.uniform(1.05, 1.45), 4)),
        )


###############################################################################
# Main entry point
###############################################################################

def build_augmented_db(db_path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Recreate tables from scratch (idempotent for simplicity)
    create_tables(cur)

    # Purge existing data (if any) so regeneration is deterministic
    cur.execute("DELETE FROM yearly_interest_expenses;")
    cur.execute("DELETE FROM notes;")
    cur.execute("DELETE FROM libor_history;")
    cur.execute("DELETE FROM fx_rates;")

    # Seed deterministic answer-critical data & noisy extras
    seed_core_data(cur)
    seed_noise_tables(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    build_augmented_db(args.output)
