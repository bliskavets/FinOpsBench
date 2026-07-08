import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
Step 5 – Augmented synthetic database generator
------------------------------------------------
This script produces a richer SQLite database than the initial one.  The
information necessary to answer the target question (total cash spent on stock
repurchases during November 2005) is still present, yet it is now buried inside
multiple related tables and surrounded by distracting, but realistic‐looking,
unrelated data.

Schema overview (only the first two tables are required for the answer):

1. repurchase_programs
     program_id  INTEGER  primary-key
     announcement_date TEXT  (ISO yyyy-mm-dd)
     authorization_amount_mm REAL
     start_date TEXT
     end_date   TEXT
     description TEXT

2. repurchase_transactions
     txn_id       INTEGER primary-key
     program_id   INTEGER – FK → repurchase_programs(program_id)
     trade_date   TEXT  (ISO)
     shares_purchased INTEGER
     price_per_share  REAL

3. warrant_exercises          – noise
4. note_conversions           – noise

The logic/values for program #1 and its transactions are derived directly from
the scenario’s table:
    • November 17–30 2005  →  874 306 shares @ 26.25 USD
    • December 2005        → 1 962 213 shares @ 27.29 USD

Those aggregates are further decomposed into daily-like transactions so that an
agent must sum them up.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def iso(date_str: str) -> str:
    """Convert *date_str* (MM/DD/YY) to ISO-8601 YYYY-MM-DD."""
    m, d, y = date_str.split("/")
    y = "20" + y if len(y) == 2 else y  # crude century handling
    return f"{y}-{int(m):02d}-{int(d):02d}"

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE IF NOT EXISTS repurchase_programs (
            program_id              INTEGER PRIMARY KEY AUTOINCREMENT,
            announcement_date       TEXT NOT NULL,
            authorization_amount_mm REAL NOT NULL,
            start_date              TEXT NOT NULL,
            end_date                TEXT NOT NULL,
            description             TEXT
        );

        CREATE TABLE IF NOT EXISTS repurchase_transactions (
            txn_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id       INTEGER NOT NULL,
            trade_date       TEXT NOT NULL,
            shares_purchased INTEGER NOT NULL,
            price_per_share  REAL NOT NULL,
            FOREIGN KEY (program_id) REFERENCES repurchase_programs(program_id)
        );

        --  The following two tables are decoys / noise and are not used
        --  in the solution path.
        CREATE TABLE IF NOT EXISTS warrant_exercises (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            exercise_date TEXT,
            shares_issued INTEGER,
            cash_received REAL
        );

        CREATE TABLE IF NOT EXISTS note_conversions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            conversion_date  TEXT,
            principal_amt_mm REAL,
            shares_issued    INTEGER
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data loading routines
# ---------------------------------------------------------------------------

def load_repurchase_programs(conn: sqlite3.Connection):
    cur = conn.cursor()
    programs = [
        # program_id = 1  → the one mentioned in the scenario
        (
            iso("11/01/05"),  # announcement_date
            750.0,            # authorisation in millions
            iso("11/01/05"),  # start
            iso("12/31/06"),  # end
            "Board-approved $750 MM programme (Nov-2005 – Dec-2006)",
        ),
        # additional noise programme (not needed for the answer)
        (
            iso("03/15/10"),
            500.0,
            iso("04/01/10"),
            iso("12/31/11"),
            "Secondary $500 MM programme announced 2010",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO repurchase_programs (
            announcement_date, authorization_amount_mm, start_date, end_date, description
        ) VALUES (?,?,?,?,?);
        """,
        programs,
    )
    conn.commit()


def _insert_txns(cur, program_id: int, daily_specs):
    """Helper that inserts daily_specs → repurchase_transactions."""
    cur.executemany(
        """
        INSERT INTO repurchase_transactions (
            program_id, trade_date, shares_purchased, price_per_share
        ) VALUES (?,?,?,?);
        """,
        [(program_id, d[0], d[1], d[2]) for d in daily_specs],
    )


def load_repurchase_transactions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --------------------------------------------------------------
    # PROGRAM 1 — transactions derived from the scenario -----------
    # --------------------------------------------------------------

    # November 2005 (we distribute the 874 306 shares across 4 trade days)
    nov_txns = [
        (iso("11/18/05"), 200_000, 26.10),
        (iso("11/22/05"), 300_000, 26.30),
        (iso("11/28/05"), 150_000, 26.25),
        (iso("11/30/05"), 224_306, 26.30),
    ]

    # December 2005 — spread 1 962 213 shares across 6 trade days
    dec_txns = [
        (iso("12/02/05"), 350_000, 27.10),
        (iso("12/06/05"), 400_000, 27.20),
        (iso("12/12/05"), 300_000, 27.30),
        (iso("12/16/05"), 312_213, 27.35),
        (iso("12/21/05"), 300_000, 27.40),
        (iso("12/28/05"), 300_000, 27.50),
    ]

    _insert_txns(cur, 1, nov_txns + dec_txns)

    # --------------------------------------------------------------
    # PROGRAM 2 — completely irrelevant noise (2010-2011) ----------
    # --------------------------------------------------------------

    random.seed(42)
    start_date = datetime.strptime("2010-04-05", "%Y-%m-%d")
    for day_idx in range(180):  # ~6 months of noise trades
        trade_date = start_date + timedelta(days=day_idx)
        if trade_date.weekday() >= 5:  # skip weekends
            continue
        shares = random.randint(50_000, 300_000)
        price = round(random.uniform(18.0, 25.0), 2)
        cur.execute(
            """
            INSERT INTO repurchase_transactions (program_id, trade_date, shares_purchased, price_per_share)
            VALUES (?,?,?,?);
            """,
            (2, trade_date.date().isoformat(), shares, price),
        )

    conn.commit()


def load_noise_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # warrant_exercises (entirely superfluous)
    warrant_rows = [
        (iso("08/15/05"), 55_729, 1_800_000.00),
        (iso("01/10/06"), 10_000, 350_000.00),
    ]
    cur.executemany(
        """
        INSERT INTO warrant_exercises (exercise_date, shares_issued, cash_received)
        VALUES (?,?,?);
        """,
        warrant_rows,
    )

    # note conversions (superfluous)
    note_rows = [
        (iso("09/01/05"), 57.1, 4_670_335),
    ]
    cur.executemany(
        """
        INSERT INTO note_conversions (conversion_date, principal_amt_mm, shares_issued)
        VALUES (?,?,?);
        """,
        note_rows,
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        load_repurchase_programs(conn)
        load_repurchase_transactions(conn)
        load_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Target path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
