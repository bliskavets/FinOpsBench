import argparse
import sqlite3
from pathlib import Path
import random
import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
This script generates a *richer* SQLite database than the minimal one that was
created in the previous step.  The goal is to make the environment harder for
an autonomous agent by
  • splitting useful information across multiple related tables, and
  • filling the database with additional, realistic-looking but ultimately
    irrelevant records that may act as distractions.

Even though the schema is now more complex, the essential data required to
answer the question – the Asset Retirement Obligations (ARO) balances as of
January 1 2002 and 2003 – is still present (albeit indirectly).

Schema overview
===============
1. obligation_accounts
   • obligation_id      INTEGER PRIMARY KEY
   • obligation_code    TEXT UNIQUE        – short mnemonic (e.g. "ARO")
   • description        TEXT

2. obligation_balance_snapshots
   • snapshot_id        INTEGER PRIMARY KEY
   • obligation_id      INTEGER  – FK → obligation_accounts
   • as_of_date         TEXT     – ISO date (YYYY-MM-DD)
   • fiscal_year        INTEGER  – convenience column
   • amount_millions    REAL
   • FOREIGN KEY(obligation_id) REFERENCES obligation_accounts(obligation_id)

3. obligation_adjustments         (noise / distraction)
   • adj_id             INTEGER PRIMARY KEY
   • obligation_id      INTEGER
   • adjust_date        TEXT
   • amount_delta       REAL      – +/- change in millions
   • reason             TEXT

4. fiscal_year_metadata           (noise / distraction)
   • year               INTEGER PRIMARY KEY
   • inflation_rate_pct REAL
   • notes              TEXT

Important rows
==============
obligation_accounts:
    (1, "ARO", "Asset retirement obligation")

obligation_balance_snapshots:
    • (obligation_id=1, as_of_date="2003-01-01", fiscal_year=2003, amount=339.0)
    • (obligation_id=1, as_of_date="2002-01-01", fiscal_year=2002, amount=316.0)
Other random rows are added for increased complexity but are NOT needed to
solve the task.
"""


def _create_tables(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_accounts (
            obligation_id   INTEGER PRIMARY KEY,
            obligation_code TEXT UNIQUE NOT NULL,
            description     TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_balance_snapshots (
            snapshot_id     INTEGER PRIMARY KEY,
            obligation_id   INTEGER NOT NULL,
            as_of_date      TEXT    NOT NULL,    -- ISO date string
            fiscal_year     INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            FOREIGN KEY(obligation_id) REFERENCES obligation_accounts(obligation_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_adjustments (
            adj_id          INTEGER PRIMARY KEY,
            obligation_id   INTEGER NOT NULL,
            adjust_date     TEXT    NOT NULL,
            amount_delta    REAL    NOT NULL,
            reason          TEXT,
            FOREIGN KEY(obligation_id) REFERENCES obligation_accounts(obligation_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year_metadata (
            year            INTEGER PRIMARY KEY,
            inflation_rate_pct REAL,
            notes           TEXT
        );
        """
    )


def _seed_core_data(cur: sqlite3.Cursor) -> None:
    """Insert the rows that are essential for the task (plus some distractors)."""
    # ----------------------------------------------------------------------------------
    # obligation_accounts
    # ----------------------------------------------------------------------------------
    core_accounts = [
        (1, "ARO", "Asset retirement obligation"),
        (2, "ECO", "Environmental cleanup obligation"),
        (3, "REO", "Refinery exit obligation"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO obligation_accounts (obligation_id, obligation_code, description) VALUES (?, ?, ?);",
        core_accounts,
    )

    # ----------------------------------------------------------------------------------
    # obligation_balance_snapshots –– include required rows + lots of noise
    # ----------------------------------------------------------------------------------
    snapshots = [
        # --- Mandatory data for the question ---
        (1, "2003-01-01", 2003, 339.0),
        (1, "2002-01-01", 2002, 316.0),
    ]

    # Generate extra (distracting) historical data for other obligations and
    # other dates.
    random.seed(42)
    for year in range(1998, 2006):
        for obl_id in (2, 3):
            # Random amount between 100 and 600
            amount = random.randint(100, 600) + random.random()
            date_str = f"{year}-01-01"
            snapshots.append((obl_id, date_str, year, amount))

    # Bulk insert.
    cur.executemany(
        """
        INSERT INTO obligation_balance_snapshots (obligation_id, as_of_date, fiscal_year, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        snapshots,
    )

    # ----------------------------------------------------------------------------------
    # obligation_adjustments – pure noise, unrelated to the question
    # ----------------------------------------------------------------------------------
    adjustments = []
    reasons = ["currency translation adjustment", "field abandonment", "regulatory fine"]
    for i in range(1, 31):
        obl_id = random.choice([1, 2, 3])
        delta = round(random.uniform(-30, 30), 2)
        rand_date = datetime.date(2002 + random.randint(0, 3), random.randint(1, 12), random.randint(1, 28))
        adjustments.append((obl_id, rand_date.isoformat(), delta, random.choice(reasons)))

    cur.executemany(
        """
        INSERT INTO obligation_adjustments (obligation_id, adjust_date, amount_delta, reason)
        VALUES (?, ?, ?, ?);
        """,
        adjustments,
    )

    # ----------------------------------------------------------------------------------
    # fiscal_year_metadata – more noise
    # ----------------------------------------------------------------------------------
    fy_meta = []
    for yr in range(1998, 2007):
        # Some plausible inflation rates
        rate = round(random.uniform(1.0, 4.0), 2)
        fy_meta.append((yr, rate, "auto-generated"))

    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year_metadata (year, inflation_rate_pct, notes) VALUES (?, ?, ?);",
        fy_meta,
    )


def create_augmented_db(db_path: Path):
    """Create the augmented database at *db_path*."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    _create_tables(cur)
    _seed_core_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the QA task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
