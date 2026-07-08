import argparse
import random
import sqlite3
from datetime import date, timedelta

"""
Augmented synthetic DB generator (FIXED VERSION)
================================================
Root–cause of previous failure
-----------------------------
The *simple* generator created a table called `debt_maturities` **without** the
`schedule_id` column.  When this "augmented" generator ran afterwards it hit a
schema-mismatch because the table already existed.  `CREATE TABLE IF NOT
EXISTS` left the old structure untouched, and the subsequent `INSERT` that
included the `schedule_id` column failed with:

    sqlite3.OperationalError: table debt_maturities has no column named schedule_id

Fix
---
Before we build the new schema we *drop* the legacy tables (if any) so that we
start from a clean slate that matches the richer schema.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def drop_legacy_tables(cur: sqlite3.Cursor) -> None:
    """Remove any pre-existing tables from an earlier simpler schema."""
    # Child tables first to satisfy FK constraints if present
    cur.execute("DROP TABLE IF EXISTS debt_maturities;")
    cur.execute("DROP TABLE IF EXISTS debt_schedules;")
    cur.execute("DROP TABLE IF EXISTS companies;")


def build_schema(cur: sqlite3.Cursor) -> None:
    """Create the augmented schema."""

    # Companies master list
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Each 10-K / 10-Q reporting date gets its own schedule header
    cur.execute(
        """
        CREATE TABLE debt_schedules (
            schedule_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL,
            statement_date TEXT NOT NULL,        -- ISO YYYY-MM-DD
            currency       TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Detailed maturity buckets
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            schedule_id      INTEGER NOT NULL,
            year_label       TEXT NOT NULL,
            amount_millions  INTEGER NOT NULL,
            PRIMARY KEY (schedule_id, year_label),
            FOREIGN KEY (schedule_id) REFERENCES debt_schedules(schedule_id)
        );
        """
    )

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(company_name) VALUES (?);", (name,))
    cur.execute("SELECT company_id FROM companies WHERE company_name = ?;", (name,))
    return cur.fetchone()[0]


def insert_schedule(cur: sqlite3.Cursor, company_id: int, statement_date: str) -> int:
    cur.execute(
        "INSERT INTO debt_schedules(company_id, statement_date, currency) VALUES (?, ?, 'USD');",
        (company_id, statement_date),
    )
    return cur.lastrowid


def insert_maturities(cur: sqlite3.Cursor, schedule_id: int, mapping: dict) -> None:
    for yr_lbl, amt in mapping.items():
        cur.execute(
            "INSERT INTO debt_maturities(schedule_id, year_label, amount_millions) VALUES (?, ?, ?);",
            (schedule_id, yr_lbl, amt),
        )


# ---------------------------------------------------------------------------
# Primary data population logic (signal + noise)
# ---------------------------------------------------------------------------

def populate_data(cur: sqlite3.Cursor) -> None:
    """Populate the DB with both the **signal** data (Celanese) and distractors."""

    # 1️⃣  Celanese (signal)
    celanese_id = insert_company(cur, "Celanese Corporation")

    # Debt schedule per the DEC-31-2005 statement (values from scenario)
    true_schedule_id = insert_schedule(cur, celanese_id, "2005-12-31")
    true_maturities = {
        "2006": 155,
        "2007": 29,
        "2008": 22,
        "2009": 40,
        "2010": 28,
        "thereafter": 3163,
        "total": 3437,
    }
    insert_maturities(cur, true_schedule_id, true_maturities)

    # Extra Celanese schedule (noise) – MAR-31-2004 with different numbers
    old_schedule_id = insert_schedule(cur, celanese_id, "2004-03-31")
    noisy_maturities = {
        "2005": 120,
        "2006": 100,
        "2007": 50,
        "2008": 30,
        "2009": 10,
        "2010": 5,
        "thereafter": 2500,
        "total": 2815,
    }
    insert_maturities(cur, old_schedule_id, noisy_maturities)

    # 2️⃣  Distractor companies with random data
    random.seed(42)
    other_companies = [
        "ABC Industries",
        "Global Widgets Inc.",
        "XYZ Holdings",
        "ExampleCo",
    ]

    for name in other_companies:
        cid = insert_company(cur, name)
        for _ in range(random.randint(1, 3)):
            rnd_date = date(2000, 1, 1) + timedelta(days=random.randint(0, 4000))
            sched_id = insert_schedule(cur, cid, rnd_date.isoformat())
            # Random maturities 2001-2012
            for yr in range(2001, 2013):
                insert_maturities(cur, sched_id, {str(yr): random.randint(1, 500)})
            insert_maturities(cur, sched_id, {"thereafter": random.randint(500, 3000)})
            insert_maturities(cur, sched_id, {"total": random.randint(2000, 8000)})


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite database file",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # 🔄  Start fresh: drop any legacy/simple tables before building the new schema
    drop_legacy_tables(cur)

    build_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database successfully written to: {args.output}")


if __name__ == "__main__":
    main()
