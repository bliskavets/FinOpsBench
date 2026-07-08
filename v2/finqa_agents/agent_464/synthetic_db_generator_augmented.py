import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

"""--------------------------------------------------------------------------
synthetic_db_generator_augmented.py  (STEP-5)
--------------------------------------------------------------------------
This *augmented* database is a richer, more realistic version of the tiny
schema produced in STEP-2.  The goal is to preserve the facts needed to
answer our target question while increasing the amount of potentially
confusing data and table relationships that an automated agent will have to
navigate.

Schema overview
===============
1. loans
   • id (PK)
   • loan_name
   • start_year (first calendar year in which the loan is outstanding)
   • currency (ISO-4217)

2. payment_levels   –  one row per *change* in the scheduled principal level
   • id (PK)
   • loan_id  → loans.id
   • effective_year   – calendar year when this level first applies
   • quarterly_amount_million  – USD-millions of principal due **each** quarter

3. payments         –  actual per-quarter cash outflows (synthetic)
   • id (PK)
   • loan_id  → loans.id
   • payment_date  – ISO date (YYYY-MM-DD) representing the quarter-end
   • amount_million – principal amount paid that quarter (USD-millions)

Only the facts for the *UK Acquisition Term Loan* are relevant to the final
answer but two additional distractor loans are introduced so that a naïve
agent might fetch irrelevant rows.  The `payments` table contains a full
quarter-by-quarter expansion (2007-2013) for every loan, making direct search
more expensive and noisy if attempted.
--------------------------------------------------------------------------"""

###########################################################################
# Helper functions
###########################################################################

def quarter_dates(start_year: int, end_year: int):
    """Yield calendar dates (as `datetime.date`) corresponding to 31-Mar, 30-Jun,
    30-Sep and 31-Dec for every year in *[start_year, end_year]* inclusive.
    """
    for year in range(start_year, end_year + 1):
        for month, day in [(3, 31), (6, 30), (9, 30), (12, 31)]:
            yield datetime(year, month, day).date()


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS loans (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_name   TEXT NOT NULL UNIQUE,
            start_year  INTEGER NOT NULL,
            currency    TEXT  NOT NULL DEFAULT 'USD'
        );

        CREATE TABLE IF NOT EXISTS payment_levels (
            id                          INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_id                     INTEGER NOT NULL,
            effective_year              INTEGER NOT NULL,
            quarterly_amount_million    INTEGER NOT NULL,
            FOREIGN KEY (loan_id) REFERENCES loans(id)
        );

        CREATE TABLE IF NOT EXISTS payments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_id         INTEGER NOT NULL,
            payment_date    TEXT    NOT NULL, -- YYYY-MM-DD
            amount_million  INTEGER NOT NULL,
            FOREIGN KEY (loan_id) REFERENCES loans(id)
        );
        """
    )
    conn.commit()


def seed_loans(conn: sqlite3.Connection):
    """Insert three loans: one *true* loan plus two decoys.  Return dict name→id."""
    loans = [
        ("UK Acquisition Term Loan", 2008, "USD"),
        ("Bridge Loan",               2007, "USD"),
        ("Revolver A",                2009, "USD"),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO loans (loan_name, start_year, currency) VALUES (?,?,?);", loans)
    conn.commit()

    rows = cur.execute("SELECT id, loan_name FROM loans;").fetchall()
    return {name: lid for (lid, name) in rows}


def seed_payment_levels(conn: sqlite3.Connection, loan_ids: dict):
    """Populate the `payment_levels` table with both relevant and irrelevant data."""
    levels = [
        # UK Acquisition Term Loan  – *relevant*
        (loan_ids["UK Acquisition Term Loan"], 2008, 5),
        (loan_ids["UK Acquisition Term Loan"], 2010, 10),
        (loan_ids["UK Acquisition Term Loan"], 2011, 15),

        # Bridge Loan – decoy
        (loan_ids["Bridge Loan"], 2007, 8),
        (loan_ids["Bridge Loan"], 2009, 12),

        # Revolver A – decoy
        (loan_ids["Revolver A"], 2009, 4),
        (loan_ids["Revolver A"], 2012, 9),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO payment_levels (loan_id, effective_year, quarterly_amount_million) VALUES (?,?,?);",
        levels,
    )
    conn.commit()


def level_for_year(level_rows, year):
    """Given ordered *level_rows* [(effective_year, amount), …] determine which
    amount applies in a given calendar *year*."""
    # Assume level_rows sorted by effective_year ascending
    current = level_rows[0][1]
    for eff_year, amt in level_rows:
        if year >= eff_year:
            current = amt
        else:
            break
    return current


def seed_payments(conn: sqlite3.Connection, loan_ids: dict):
    """Create explicit quarterly cash-flow rows for 2007-2013 for every loan."""
    cur = conn.cursor()

    # Fetch payment level timelines for each loan once
    level_map = {}
    for name, lid in loan_ids.items():
        rows = cur.execute(
            "SELECT effective_year, quarterly_amount_million "
            "FROM payment_levels WHERE loan_id = ? ORDER BY effective_year;",
            (lid,),
        ).fetchall()
        level_map[lid] = rows

    bulk_rows = []
    for lid, level_rows in level_map.items():
        start_year = cur.execute(
            "SELECT start_year FROM loans WHERE id = ?;", (lid,)
        ).fetchone()[0]
        for dt in quarter_dates(start_year, 2013):
            amt = level_for_year(level_rows, dt.year)
            bulk_rows.append((lid, dt.isoformat(), amt))

    cur.executemany(
        "INSERT INTO payments (loan_id, payment_date, amount_million) VALUES (?,?,?);",
        bulk_rows,
    )
    conn.commit()


###########################################################################
# Main entry-point
###########################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate AUGMENTED synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Recreate afresh

    with sqlite3.connect(str(db_path)) as conn:
        build_schema(conn)
        loan_ids = seed_loans(conn)
        seed_payment_levels(conn, loan_ids)
        seed_payments(conn, loan_ids)

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
