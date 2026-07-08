import argparse
import os
import sqlite3
from datetime import date

"""
This *augmented* database generator builds a significantly richer schema than
`synthetic_db_generator.py`.  The idea is to force an agent to navigate several
inter-related tables (and to ignore plenty of irrelevant rows) in order to
retrieve the numbers required to answer the question.

Schema overview (only the tables relevant for the *correct* path are
explained; extra noisy tables are added to increase complexity):

1. companies(id PK, name TEXT UNIQUE)
   – A list of companies that issue dividends.

2. dividend_declarations(id PK, company_id FK→companies.id, year INTEGER,
                         amount_declared REAL)
   – One row per declaration event (company/year level).

3. payment_batches(id PK, company_id FK→companies.id, year INTEGER,
                   payment_date TEXT)
   – A company can distribute the dividends it declared for a given year in
     one or more payment batches in *subsequent* fiscal years.

4. dividend_payments(id PK, batch_id FK→payment_batches.id, tranche_no INTEGER,
                     amount_paid REAL)
   – Each payment batch can be split into multiple tranches; the total paid for
     a year is obtained by summing the `amount_paid` of all tranches whose
     parent batch belongs to that company & year.

Extra noise tables (never used in the correct solution but potentially
confusing):
   • share_classes, treasury_operations, equity_issuances

The data inserted covers:
   – The Hartford (id=1) for 2002–2004 with the exact numbers appearing in the
     scenario (declared: 262/300/331 and paid: 257/291/325).
   – Two unrelated companies with randomised but *similar* data meant to trap
     shallow heuristics.

Running
-------
python synthetic_db_generator_augmented.py --output synthetic_finance.db

If the file already exists it will be overwritten to keep the script
idempotent.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


# ---------------------------------------------------------------------------
# Database creation & population
# ---------------------------------------------------------------------------


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE dividend_declarations (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id       INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            amount_declared  REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE payment_batches (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,  -- fiscal year the dividend relates to
            payment_date TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE dividend_payments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id    INTEGER NOT NULL,
            tranche_no  INTEGER NOT NULL,
            amount_paid REAL    NOT NULL,
            FOREIGN KEY(batch_id) REFERENCES payment_batches(id)
        );

        /* --- noisy / distraction tables --- */
        CREATE TABLE share_classes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER,
            class_name  TEXT,
            vote_ratio  REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE treasury_operations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER,
            op_date     TEXT,
            description TEXT,
            amount      REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE equity_issuances (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER,
            issue_date  TEXT,
            shares      INTEGER,
            price       REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )


def _seed_companies(cur: sqlite3.Cursor):
    companies = [
        (1, "The Hartford"),
        (2, "Acme Corp."),
        (3, "Globex Inc."),
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES(?, ?);", companies)


def _seed_dividends_and_payments(cur: sqlite3.Cursor):
    # Helper to insert declaration + payment breakdown
    def add_dividend(company_id: int, year: int, declared: float, paid_tranches):
        # declared entry
        cur.execute(
            "INSERT INTO dividend_declarations(company_id, year, amount_declared) VALUES(?, ?, ?);",
            (company_id, year, declared),
        )
        # payment batch (only one batch per year in this model, could be >1)
        payment_date = date(year + 1, 1, 3).isoformat()  # e.g. 2005-01-03 for FY-2004
        cur.execute(
            "INSERT INTO payment_batches(company_id, year, payment_date) VALUES(?, ?, ?);",
            (company_id, year, payment_date),
        )
        batch_id = cur.lastrowid
        # insert tranches
        for idx, amt in enumerate(paid_tranches, start=1):
            cur.execute(
                "INSERT INTO dividend_payments(batch_id, tranche_no, amount_paid) VALUES(?, ?, ?);",
                (batch_id, idx, amt),
            )

    # --------------------------------------------------------------------
    # The Hartford – data from the scenario
    # --------------------------------------------------------------------
    add_dividend(1, 2002, 262.0, [200.0, 57.0])   # total 257
    add_dividend(1, 2003, 300.0, [150.0, 141.0])  # total 291
    add_dividend(1, 2004, 331.0, [200.0, 125.0])  # total 325

    # --------------------------------------------------------------------
    # Distractor companies with plausible but irrelevant data
    # --------------------------------------------------------------------
    add_dividend(2, 2004, 50.0, [40.0])            # Acme Corp.
    add_dividend(3, 2004, 120.0, [60.0, 55.0])     # Globex Inc. (total 115)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def create_augmented_db(db_path: str):
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _seed_companies(cur)
    _seed_dividends_and_payments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the generated SQLite DB.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
