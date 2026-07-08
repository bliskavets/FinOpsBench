import argparse
import os
import random
import sqlite3
from datetime import date, timedelta

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* generator creates a noisier, multi-table SQLite database that
# still contains everything required to compute the first-installment amount of
# the $1.9 billion 2015 term-loan facility, yet buries the useful rows among a
# significant amount of irrelevant (but realistic-looking) finance data.  The
# relevant rows are reachable only through multiple hops (loan → principal →
# installment schedule → calculations).
# -----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Master table of all corporate loan products
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loans (
            code        TEXT PRIMARY KEY,   -- e.g. TL2015
            name        TEXT NOT NULL,
            start_year  INTEGER NOT NULL,
            description TEXT
        );
        """
    )

    # Principal table.  `unit` can be 'thousand', 'million', or 'billion'.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_principal (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_code TEXT  NOT NULL,
            amount    REAL  NOT NULL,
            unit      TEXT  NOT NULL,
            currency  TEXT  NOT NULL,
            FOREIGN KEY (loan_code) REFERENCES loans(code)
        );
        """
    )

    # Installment schedule percentages for every loan
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS installment_schedule (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_code      TEXT NOT NULL,
            installment_no INTEGER NOT NULL,
            percentage     REAL NOT NULL,          -- percent of principal
            due_date       TEXT NOT NULL,          -- ISO-8601
            notes          TEXT,
            FOREIGN KEY (loan_code) REFERENCES loans(code)
        );
        """
    )

    # Extra noise: interest-rate table (never used by the solution but can
    # distract an agent if it explores blindly).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_rates (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_code TEXT NOT NULL,
            rate_type TEXT NOT NULL,     -- e.g. LIBOR, FIXED
            margin    REAL NOT NULL,
            FOREIGN KEY (loan_code) REFERENCES loans(code)
        );
        """
    )

    conn.commit()


def _insert_irrelevant_loans(cur: sqlite3.Cursor) -> None:
    """Populate the DB with a handful of extra loans that are *not* part of the
    target answer so that an agent has more opportunities to get sidetracked.
    """
    noise_loans = [
        ("TL2012", "2012 Bridge Loan", 2012),
        ("RC2013", "2013 Revolving Credit Facility", 2013),
        ("TL2018", "2018 Aircraft Financing Loan", 2018),
        ("BOND2020", "2020 Senior Secured Notes", 2020),
    ]
    for code, name, yr in noise_loans:
        cur.execute("INSERT INTO loans(code, name, start_year) VALUES(?,?,?)", (code, name, yr))
        # Principal (random, unrealistic units purposely mixed)
        unit = random.choice(["million", "billion", "thousand"])
        amount = round(random.uniform(200, 5000), 2)
        cur.execute(
            "INSERT INTO loan_principal(loan_code, amount, unit, currency) VALUES(?,?,?,?)",
            (code, amount, unit, "USD"),
        )
        # Installments – generate a couple of bogus rows
        for inst_no in range(1, 4):
            pct = random.choice([0.5, 1.0, 1.5, 2.0])
            due = date(yr + inst_no, random.randint(1, 12), random.randint(1, 28))
            cur.execute(
                """INSERT INTO installment_schedule
                       (loan_code, installment_no, percentage, due_date, notes)
                       VALUES (?,?,?,?,?)""",
                (code, inst_no, pct, due.isoformat(), "Auto-generated noise row"),
            )
        # Interest-rate noise
        cur.execute(
            "INSERT INTO interest_rates(loan_code, rate_type, margin) VALUES (?,?,?)",
            (code, "LIBOR", round(random.uniform(1.0, 4.0), 2)),
        )


def _populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣ Insert the *target* loan – 2015 Term Loan Facility
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT INTO loans(code, name, start_year, description) VALUES (?,?,?,?)",
        (
            "TL2015",  # code
            "2015 Term Loan Facility",  # name
            2015,  # start year
            "USD $1.9 billion secured term-loan facility repayable in annual "
            "installments; first installment 1.25 % on 2016-06-27.",
        ),
    )

    # Store principal deliberately in *millions* to force a unit conversion.
    cur.execute(
        "INSERT INTO loan_principal(loan_code, amount, unit, currency) VALUES (?,?,?,?)",
        ("TL2015", 1900.0, "million", "USD"),
    )

    # First installment 1.25 % due 2016-06-27
    cur.execute(
        """INSERT INTO installment_schedule
               (loan_code, installment_no, percentage, due_date, notes)
               VALUES (?,?,?,?,?)""",
        (
            "TL2015",
            1,
            1.25,
            "2016-06-27",
            "First annual installment (1.25 % of principal)",
        ),
    )

    # A couple of additional (but unused) installments for completeness
    cur.execute(
        "INSERT INTO installment_schedule(loan_code, installment_no, percentage, due_date) VALUES (?,?,?,?)",
        ("TL2015", 2, 1.0, "2017-06-27"),
    )
    cur.execute(
        "INSERT INTO installment_schedule(loan_code, installment_no, percentage, due_date) VALUES (?,?,?,?)",
        ("TL2015", 3, 1.0, "2018-06-27"),
    )

    # Interest-rate row (also unused by the solution)
    cur.execute(
        "INSERT INTO interest_rates(loan_code, rate_type, margin) VALUES (?,?,?)",
        ("TL2015", "LIBOR", 2.75),
    )

    # ------------------------------------------------------------------
    # 2️⃣ Insert a collection of irrelevant/decoy loans with noisy data
    # ------------------------------------------------------------------
    _insert_irrelevant_loans(cur)

    conn.commit()


# -----------------------------------------------------------------------------
# Top-level builder
# -----------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    # Ensure directory exists
    if os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Remove existing DB for a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help=f"Path to write SQLite DB (default: {DB_DEFAULT_PATH})",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()