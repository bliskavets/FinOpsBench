import argparse
import random
import sqlite3
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic (augmented) DB generator
# ---------------------------------------------------------------------------
# The goal of the *augmented* generator is to create a noisier and richer schema
# than the minimal one that was sufficient for the basic environment.  The
# information required to answer the question (Dec-31 balances for commercial
# mortgage recourse obligations for 2014 and 2013) is still present, but it is
# now buried inside a bigger schema containing additional obligation types,
# dates, and misleading records.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create a richer schema consisting of two core tables:

    1. obligation_types      – list of distinct obligation categories
    2. obligation_balances   – point-in-time balances for every obligation

    The primary key of *obligation_balances* is surrogate; the logical key is
    (obligation_type_id, balance_date).
    """
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS obligation_balances;
        DROP TABLE IF EXISTS obligation_types;
        """
    )

    # obligation_types: CMRO – Commercial Mortgage Recourse Obligations (target)
    cur.execute(
        """
        CREATE TABLE obligation_types (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            code         TEXT UNIQUE NOT NULL,
            display_name TEXT NOT NULL
        )
        """
    )

    # obligation_balances: a record per date per obligation type
    # balance_date is stored as ISO-8601 string YYYY-MM-DD for simplicity
    cur.execute(
        """
        CREATE TABLE obligation_balances (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_type_id  INTEGER NOT NULL,
            balance_date        TEXT    NOT NULL,   -- ISO date
            balance_millions    REAL    NOT NULL,
            FOREIGN KEY (obligation_type_id) REFERENCES obligation_types(id)
        )
        """
    )

    conn.commit()


def seed_reference_data(conn: sqlite3.Connection):
    """Insert reference rows into *obligation_types*."""
    cur = conn.cursor()
    types = [
        ("CMRO", "Commercial Mortgage Recourse Obligations"),  # <-- target
        ("RMRO", "Residential Mortgage Repurchase Obligations"),
        ("HEQC", "Home-Equity Qualified Collateral"),
        ("CCF1", "Credit Card Fraud Indemnifications"),
    ]
    cur.executemany("INSERT INTO obligation_types (code, display_name) VALUES (?, ?)", types)
    conn.commit()


# Helper – fetch id for a given code

def _type_id(conn: sqlite3.Connection, code: str) -> int:
    return conn.execute("SELECT id FROM obligation_types WHERE code = ?", (code,)).fetchone()[0]


# ---------------------------------------------------------------------------
# Seed synthetic balances
# ---------------------------------------------------------------------------

def seed_balances(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Target rows needed to answer the question
    cmro_id = _type_id(conn, "CMRO")
    target_rows = [
        (cmro_id, date(2014, 12, 31), 35.0),
        (cmro_id, date(2013, 12, 31), 33.0),
    ]

    # Additional decoys for the same obligation type (other dates / years)
    decoy_cmro_rows = [
        (cmro_id, date(2014, 6, 30), 34.1),
        (cmro_id, date(2013, 6, 30), 32.7),
        (cmro_id, date(2012, 12, 31), 36.5),
        (cmro_id, date(2015, 12, 31), 31.9),
    ]

    # Create random data for the remaining obligation types across multiple
    # dates so that the DB looks realistic and more noisy.
    other_type_codes = ["RMRO", "HEQC", "CCF1"]
    other_rows = []
    for code in other_type_codes:
        type_id = _type_id(conn, code)
        for yr in range(2011, 2016):
            # December-31 record
            bal = round(random.uniform(10, 300), 2)
            other_rows.append((type_id, date(yr, 12, 31), bal))
            # Mid-year record – June-30
            bal_mid = round(random.uniform(10, 300), 2)
            other_rows.append((type_id, date(yr, 6, 30), bal_mid))

    # Consolidate and insert
    all_rows = target_rows + decoy_cmro_rows + other_rows
    cur.executemany(
        """
        INSERT INTO obligation_balances (obligation_type_id, balance_date, balance_millions)
        VALUES (?, ?, ?)
        """,
        [(oid, d.isoformat(), bal) for (oid, d, bal) in all_rows],
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    seed_reference_data(conn)
    seed_balances(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove to ensure a clean slate

    create_augmented_database(db_path)


if __name__ == "__main__":
    main()
