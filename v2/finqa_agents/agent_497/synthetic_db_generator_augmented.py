import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py

This script creates an augmented, richer SQLite database that still contains
all the information required to solve the BlackRock amortisation-versus-credit
facility question but in a more convoluted structure.  Additional, irrelevant
rows are inserted to raise the reasoning difficulty for agents.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Intangible assets side
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_category (
            category_id     INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            finite_life     INTEGER NOT NULL,  -- 1 = finite-lived, 0 = indefinite
            notes           TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortisation_schedule (
            category_id     INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            expense_mn      REAL    NOT NULL, -- amount expressed in millions USD
            PRIMARY KEY (category_id, fiscal_year),
            FOREIGN KEY (category_id) REFERENCES asset_category(category_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Credit facilities side (split into two tables to add indirection)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility (
            facility_id     INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            facility_type   TEXT,               -- e.g. "revolving credit", "term loan"
            secured_flag    TEXT,               -- "secured" / "unsecured"
            inception_date  DATE,
            currency        TEXT DEFAULT 'USD'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_limit (
            facility_id     INTEGER NOT NULL,
            limit_amount    REAL    NOT NULL,   -- numeric part (e.g. 2.5 or 500)
            magnitude       TEXT    NOT NULL,   -- 'million' / 'billion'
            as_of_date      DATE    NOT NULL,
            PRIMARY KEY (facility_id, as_of_date),
            FOREIGN KEY (facility_id) REFERENCES facility(facility_id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

def seed_intangible_assets(conn: sqlite3.Connection):
    cur = conn.cursor()

    categories = [
        # id, name, finite_life
        (1, "Finite-lived management contracts", 1, "Contracts acquired in various transactions"),
        (2, "Finite-lived trade names / trademarks", 1, "Non-core – distraction row"),
        (3, "Indefinite-lived management contracts", 0, "Not amortised – distraction row"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO asset_category (category_id, name, finite_life, notes) VALUES (?, ?, ?, ?);",
        categories,
    )

    # Real numbers needed for the task – ONLY for category_id 1.
    amort_rows = [
        (1, 2010, 160.0),
        (1, 2011, 157.0),
        (1, 2012, 156.0),
        (1, 2013, 155.0),
        (1, 2014, 149.0),
    ]

    # Add a couple of irrelevant amortisation entries to increase noise
    amort_rows.extend(
        [
            (2, 2010, 50.0),
            (2, 2011, 48.0),
            (3, 2010, 0.0),  # indefinite – normally zero, but still a row
        ]
    )

    cur.executemany(
        "INSERT OR REPLACE INTO amortisation_schedule (category_id, fiscal_year, expense_mn) VALUES (?, ?, ?);",
        amort_rows,
    )
    conn.commit()


def seed_credit_facilities(conn: sqlite3.Connection):
    cur = conn.cursor()

    facilities = [
        # facility_id, name, facility_type, secured_flag, inception_date
        (1, "2007 unsecured revolving credit facility", "revolving credit", "unsecured", "2007-08-15"),
        (2, "2010 secured revolving credit facility", "revolving credit", "secured", "2010-06-01"),
        (3, "2012 unsecured term loan", "term loan", "unsecured", "2012-01-10"),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO facility (facility_id, name, facility_type, secured_flag, inception_date) VALUES (?, ?, ?, ?, ?);",
        facilities,
    )

    # facility_limit rows – multiply dates to add indirection
    limits = [
        # facility_id, limit_amount, magnitude, as_of_date
        (1, 2.5, "billion", "2009-12-31"),   # The key number we need (2.5 billion)
        (1, 3.0, "billion", "2010-12-31"),   # Increased commitment later – distraction
        (2, 1.0, "billion", "2010-12-31"),   # Irrelevant facility
        (3, 500, "million", "2012-03-31"),   # Term loan, irrelevant
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO facility_limit (facility_id, limit_amount, magnitude, as_of_date) VALUES (?, ?, ?, ?);",
        limits,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Build DB fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        seed_intangible_assets(conn)
        seed_credit_facilities(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
