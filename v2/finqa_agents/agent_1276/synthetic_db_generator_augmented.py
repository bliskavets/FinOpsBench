import argparse
import sqlite3
import os
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a **richer / noisier** SQLite database than the minimal one
from the previous step.  The goal is to keep the path to the correct answer
intact while adding distracting data and a slightly more involved schema so
that an agent must perform several hops to obtain the needed figures.

Schema overview
===============
1. loans
   - loan_id       : INTEGER PRIMARY KEY
   - loan_name     : TEXT (e.g. "U.S. Term Loan Facility")
   - currency      : TEXT (we keep everything in USD for simplicity)

2. loan_transactions
   - tx_id         : INTEGER PRIMARY KEY
   - loan_id       : INTEGER REFERENCES loans(loan_id)
   - tx_date       : TEXT (ISO date)
   - year          : INTEGER (redundant, helps querying by year)
   - tx_type       : TEXT  (e.g. "principal_payment", "interest_payment")
   - amount_million: REAL  (amount **in millions** of the loan currency)

3. loan_balances
   - loan_id           : INTEGER REFERENCES loans(loan_id)
   - year              : INTEGER
   - ending_balance_bn : REAL (amount **in billions**)

The figures that matter for the final answer are:
   • Sum of 2015 principal_payment for the U.S. Term Loan Facility → 500.0 (million)
   • 2015 ending balance for the same loan                         → 2.5 (billion)

Everything else is merely noise designed to trip-up naïve approaches.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def create_connection(db_path: str) -> sqlite3.Connection:
    ensure_dir(db_path)
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Build schema
# ---------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS loan_balances;
        DROP TABLE IF EXISTS loan_transactions;
        DROP TABLE IF EXISTS loans;

        CREATE TABLE loans (
            loan_id     INTEGER PRIMARY KEY,
            loan_name   TEXT NOT NULL,
            currency    TEXT NOT NULL
        );

        CREATE TABLE loan_transactions (
            tx_id            INTEGER PRIMARY KEY,
            loan_id          INTEGER NOT NULL,
            tx_date          TEXT NOT NULL,
            year             INTEGER NOT NULL,
            tx_type          TEXT NOT NULL,
            amount_million   REAL  NOT NULL,
            FOREIGN KEY (loan_id) REFERENCES loans(loan_id)
        );

        CREATE TABLE loan_balances (
            loan_id            INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            ending_balance_bn  REAL    NOT NULL,
            PRIMARY KEY (loan_id, year),
            FOREIGN KEY (loan_id) REFERENCES loans(loan_id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Seeding helpers
# ---------------------------------------------------------------------------

def random_date_in_year(yr: int) -> str:
    """Return a random ISO date within *yr*."""
    start = date(yr, 1, 1)
    end = date(yr, 12, 31)
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).isoformat()


def seed_loans(conn: sqlite3.Connection) -> dict:
    """Insert a handful of loans and return mapping name -> id."""
    loans = [
        "U.S. Term Loan Facility",  # the important one
        "Multicurrency Revolving Facility",
        "Japan Term Loan",
        "European Notes",
        "Bridge Loan"
    ]
    cur = conn.cursor()
    ids = {}
    for name in loans:
        cur.execute(
            "INSERT INTO loans (loan_name, currency) VALUES (?, ?);",
            (name, "USD"),
        )
        ids[name] = cur.lastrowid
    conn.commit()
    return ids


def seed_transactions(conn: sqlite3.Connection, loan_ids: dict):
    """Insert both relevant and noise loan transactions."""
    cur = conn.cursor()

    # --- 1) Critical transactions for 2015 principal payments (sum to 500.0) ---
    critical_splits = [75.0, 75.0, 75.0, 275.0]  # quarterly payments
    quarters = [
        date(2015, 3, 31),
        date(2015, 6, 30),
        date(2015, 9, 30),
        date(2015, 12, 31),
    ]
    for amt, dt in zip(critical_splits, quarters):
        cur.execute(
            """INSERT INTO loan_transactions
               (loan_id, tx_date, year, tx_type, amount_million)
               VALUES (?,?,?,?,?);""",
            (
                loan_ids["U.S. Term Loan Facility"],
                dt.isoformat(),
                2015,
                "principal_payment",
                amt,
            ),
        )

    # --- 2) Interest payments & other noise for the same loan ---
    for _ in range(6):
        cur.execute(
            "INSERT INTO loan_transactions (loan_id, tx_date, year, tx_type, amount_million) VALUES (?,?,?,?,?);",
            (
                loan_ids["U.S. Term Loan Facility"],
                random_date_in_year(2015),
                2015,
                "interest_payment",
                round(random.uniform(5, 30), 2),
            ),
        )

    # --- 3) Add transactions for *other* loans across multiple years ---
    tx_types = ["principal_payment", "interest_payment", "fee"]
    for name, loan_id in loan_ids.items():
        for yr in [2014, 2015, 2016]:
            for _ in range(random.randint(2, 6)):
                cur.execute(
                    "INSERT INTO loan_transactions (loan_id, tx_date, year, tx_type, amount_million) VALUES (?,?,?,?,?);",
                    (
                        loan_id,
                        random_date_in_year(yr),
                        yr,
                        random.choice(tx_types),
                        round(random.uniform(10, 600), 2),
                    ),
                )
    conn.commit()


def seed_balances(conn: sqlite3.Connection, loan_ids: dict):
    """Insert ending balances for several years (only one of which is critical)."""
    cur = conn.cursor()

    # Important balance: 2.5bn for 2015 U.S. Term Loan Facility
    cur.execute(
        "INSERT INTO loan_balances (loan_id, year, ending_balance_bn) VALUES (?,?,?);",
        (loan_ids["U.S. Term Loan Facility"], 2015, 2.5),
    )

    # Add distractor balances
    for name, loan_id in loan_ids.items():
        for yr in [2014, 2016, 2017]:
            cur.execute(
                "INSERT INTO loan_balances (loan_id, year, ending_balance_bn) VALUES (?,?,?);",
                (loan_id, yr, round(random.uniform(0.2, 5.0), 3)),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Target path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    random.seed(42)  # deterministic noise

    with create_connection(args.output) as conn:
        build_schema(conn)
        loan_ids = seed_loans(conn)
        seed_transactions(conn, loan_ids)
        seed_balances(conn, loan_ids)

    print(f"Augmented synthetic finance DB generated at {args.output}")


if __name__ == "__main__":
    main()
