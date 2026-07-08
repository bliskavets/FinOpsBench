"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* synthetic SQLite database that captures multiple fiscal
reports for different (fictitious) companies, with a small relational schema
that separates maturity-bucket metadata from the reported balances.

The core information required to answer the benchmark question still exists
("Company 3M", report dated 2007-12-31, maturity bucket *due in one year or
less* – 231 ; total marketable securities – 1 059).  However, those figures are
now stored in separate tables and are surrounded by many irrelevant rows that
serve as distractors.

Schema (DDL)
------------
1. companies
       company_id   INTEGER   PK AUTOINCREMENT
       name         TEXT      UNIQUE NOT NULL

2. maturity_buckets
       bucket_id    INTEGER   PK AUTOINCREMENT
       name         TEXT      UNIQUE NOT NULL

3. reports
       report_id    INTEGER   PK AUTOINCREMENT
       company_id   INTEGER   NOT NULL  REFERENCES companies(company_id)
       report_date  TEXT      NOT NULL  -- ISO (YYYY-MM-DD)

4. security_balances
       balance_id   INTEGER   PK AUTOINCREMENT
       report_id    INTEGER   NOT NULL  REFERENCES reports(report_id)
       bucket_id    INTEGER   NOT NULL  REFERENCES maturity_buckets(bucket_id)
       amount       REAL      NOT NULL  -- in millions USD

An index on (report_id, bucket_id) accelerates look-ups.
"""

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def exec_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    conn.executemany(sql, rows)
    conn.commit()


# ---------------------------------------------------------------------------
# Seed data for *all* companies / buckets that will be inserted.
# ---------------------------------------------------------------------------
COMPANIES = [
    "3M",  # the company relevant to the benchmark question
    "Acme Corp",
    "Globex",  # distractors
    "Umbrella Holdings",
]

MATURITY_BUCKETS = [
    "due in one year or less",
    "due after one year through three years",
    "due after three years through five years",
    "due after five years",
    "total marketable securities",  # stored redundantly – appears in filings
]

# Pre-defined *truth* rows to guarantee the answer is recoverable
TRUTHFUL_ROWS = [
    # (company_name, report_date, bucket_name, amount)
    ("3M", "2007-12-31", "due in one year or less", 231.0),
    ("3M", "2007-12-31", "due after one year through three years", 545.0),
    ("3M", "2007-12-31", "due after three years through five years", 221.0),
    ("3M", "2007-12-31", "due after five years", 62.0),
    ("3M", "2007-12-31", "total marketable securities", 1059.0),
]

# Generate *distractor* balances for additional companies & dates  
# Numbers are arbitrary and purposely noisy.
random.seed(42)

def generate_noise_rows() -> List[Tuple[str, str, str, float]]:
    rows: List[Tuple[str, str, str, float]] = []
    for company in COMPANIES:
        for year in range(2005, 2010):
            # Skip the truthful 3M/2007 row because it is already inserted
            if company == "3M" and year == 2007:
                continue
            report_date = f"{year}-12-31"
            base_total = random.uniform(600, 2000)
            # Generate 4 maturity buckets that sum (loosely) to total
            split = random.random()
            one_or_less = round(base_total * split * 0.3, 1)
            two_to_three = round(base_total * (1 - split) * 0.4, 1)
            three_to_five = round(base_total * random.uniform(0.05, 0.2), 1)
            five_plus = round(base_total - (one_or_less + two_to_three + three_to_five), 1)

            rows.extend([
                (company, report_date, "due in one year or less", one_or_less),
                (
                    company,
                    report_date,
                    "due after one year through three years",
                    two_to_three,
                ),
                (
                    company,
                    report_date,
                    "due after three years through five years",
                    three_to_five,
                ),
                (company, report_date, "due after five years", five_plus),
                (company, report_date, "total marketable securities", base_total),
            ])
    return rows


# ---------------------------------------------------------------------------
# Main logic
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS maturity_buckets (
            bucket_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reports (
            report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            report_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS security_balances (
            balance_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER NOT NULL REFERENCES reports(report_id),
            bucket_id   INTEGER NOT NULL REFERENCES maturity_buckets(bucket_id),
            amount      REAL NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_report_bucket
            ON security_balances (report_id, bucket_id);
        """
    )
    conn.commit()


def populate_static_dimensions(conn: sqlite3.Connection):
    # Insert companies
    exec_many(
        conn,
        "INSERT OR IGNORE INTO companies (name) VALUES (?);",
        [(c,) for c in COMPANIES],
    )

    # Insert maturity buckets
    exec_many(
        conn,
        "INSERT OR IGNORE INTO maturity_buckets (name) VALUES (?);",
        [(b,) for b in MATURITY_BUCKETS],
    )


def get_id(conn: sqlite3.Connection, table: str, column: str, value: str) -> int:
    cur = conn.execute(
        f"SELECT rowid FROM {table} WHERE {column} = ? LIMIT 1;", (value,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{value}' not found in table '{table}'.")
    return int(row[0])


def insert_balances(conn: sqlite3.Connection, raw_rows: List[Tuple[str, str, str, float]]):
    # Transform (company_name, report_date, bucket_name, amount)
    transformed_rows: List[Tuple[int, str, int, float]] = []

    for company_name, report_date, bucket_name, amount in raw_rows:
        company_id = get_id(conn, "companies", "name", company_name)
        bucket_id = get_id(conn, "maturity_buckets", "name", bucket_name)

        # Ensure a matching report row exists / fetch its id
        cur = conn.execute(
            "SELECT report_id FROM reports WHERE company_id = ? AND report_date = ? LIMIT 1;",
            (company_id, report_date),
        )
        row = cur.fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO reports (company_id, report_date) VALUES (?, ?);",
                (company_id, report_date),
            )
            report_id = conn.execute("SELECT last_insert_rowid();").fetchone()[0]
        else:
            report_id = row[0]

        transformed_rows.append((report_id, bucket_id, amount))

    exec_many(
        conn,
        "INSERT INTO security_balances (report_id, bucket_id, amount) VALUES (?, ?, ?);",
        transformed_rows,
    )


def build_augmented_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()

    conn = connect(db_path)
    try:
        create_schema(conn)
        populate_static_dimensions(conn)

        # Insert truth rows first, then noise rows
        all_rows = TRUTHFUL_ROWS + generate_noise_rows()
        insert_balances(conn, all_rows)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Entry-point CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database (SQLite)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(Path(args.output))
    print(f"Augmented synthetic database created at: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
