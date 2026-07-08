import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This augmented generator builds a *richer* accounting‐style SQLite database that
still contains all the facts necessary to answer the original question, but now
spreads those facts across multiple related tables and mixes them with a
material amount of irrelevant (distractor) data.  The goal is to require an
agent to perform multi-hop reasoning (JOINs, filtering for the right account &
year, etc.) rather than querying a single, neatly-structured row.

Schema (summary)
================
1. year_dimension
      year_id        PK   – surrogate key
      calendar_year  INT  – 2009, 2010, …
      fiscal_period  TEXT – e.g. 'FY'

2. account
      account_id   PK
      account_name TEXT  – includes the account "Deferred Sales Inducements"

3. balance_snapshot
      account_id      FK
      year_id         FK
      snapshot_type   TEXT  – 'BEGIN' | 'END'
      amount          REAL

4. movement_detail   (not strictly required for the answer but provides extra
   noise and verisimilitude)
      movement_id   PK
      account_id    FK
      year_id       FK
      movement_code TEXT – e.g. 'DEF', 'AMORT_IN', 'AMORT_UNLK'
      amount        REAL

The correct answer (net change for 2010, i.e. +21) is still derivable by
computing END – BEGIN for account_name = 'Deferred Sales Inducements' and
calendar_year = 2010.
"""

# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
DSI_ACCOUNT_ID = 100  # constant used throughout the script


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented schema."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS year_dimension(
            year_id        INTEGER PRIMARY KEY,
            calendar_year  INTEGER UNIQUE NOT NULL,
            fiscal_period  TEXT DEFAULT 'FY'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS account(
            account_id   INTEGER PRIMARY KEY,
            account_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_snapshot(
            account_id    INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            snapshot_type TEXT NOT NULL CHECK (snapshot_type IN ('BEGIN','END')),
            amount        REAL NOT NULL,
            PRIMARY KEY (account_id, year_id, snapshot_type),
            FOREIGN KEY (account_id) REFERENCES account(account_id),
            FOREIGN KEY (year_id)   REFERENCES year_dimension(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS movement_detail(
            movement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id    INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            movement_code TEXT NOT NULL,
            movement_desc TEXT,
            amount        REAL NOT NULL,
            FOREIGN KEY (account_id) REFERENCES account(account_id),
            FOREIGN KEY (year_id)   REFERENCES year_dimension(year_id)
        );
        """
    )

    conn.commit()


def seed_reference_data(conn: sqlite3.Connection) -> None:
    """Populate dimension / reference tables (years & accounts)."""
    years = [(1, 2009), (2, 2010), (3, 2011), (4, 2012)]  # 2012 acts as noise
    conn.executemany(
        "INSERT OR IGNORE INTO year_dimension(year_id, calendar_year) VALUES (?, ?);",
        years,
    )

    # Core account plus a handful of distractor accounts
    accounts = [
        (DSI_ACCOUNT_ID, "Deferred Sales Inducements"),
        (101, "Unearned Revenue"),
        (102, "Claims Reserve"),
        (103, "Premium Deficiency Reserve"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO account(account_id, account_name) VALUES (?, ?);",
        accounts,
    )
    conn.commit()


def insert_balance_snapshots(conn: sqlite3.Connection) -> None:
    """Insert beginning / ending balances for all accounts & years."""
    cur = conn.cursor()

    # Ground-truth numbers for DSI (years 2009–2011)
    dsi_data = {
        2009: (553, 438),
        2010: (438, 459),
        2011: (459, 434),
    }

    snapshots = []
    for yr, (begin_amt, end_amt) in dsi_data.items():
        year_id = yr - 2008  # because 2009 maps to 1, 2010→2, etc.
        snapshots.extend([
            (DSI_ACCOUNT_ID, year_id, "BEGIN", begin_amt),
            (DSI_ACCOUNT_ID, year_id, "END",   end_amt),
        ])

    # Generate random (but realistic-looking) data for the distractor accounts
    for acc_id in (101, 102, 103):
        for year_id in range(1, 5):  # years 2009-2012
            begin = random.randint(200, 900)
            # small random drift between ‑50 and +100
            end = begin + random.randint(-50, 100)
            snapshots.extend([
                (acc_id, year_id, "BEGIN", begin),
                (acc_id, year_id, "END",   end),
            ])

    cur.executemany(
        """
        INSERT OR REPLACE INTO balance_snapshot
            (account_id, year_id, snapshot_type, amount)
        VALUES (?, ?, ?, ?);
        """,
        snapshots,
    )
    conn.commit()


def insert_movement_details(conn: sqlite3.Connection) -> None:
    """Insert line-item movements (serves primarily as clutter / extra hops)."""
    cur = conn.cursor()

    # True DSI movements for 2010 (match the original table)
    dsi_movements_true = [
        # account_id, year_id, code, desc, amount
        (DSI_ACCOUNT_ID, 2, "DEF",        "Sales inducements deferred", 31),
        (DSI_ACCOUNT_ID, 2, "AMORT_IN",   "Amortisation charged to income", -8),
        (DSI_ACCOUNT_ID, 2, "AMORT_UNLK", "Amortisation – 2014 unlock",   -2),
    ]

    # Similar data for 2009 & 2011
    dsi_movements_true += [
        (DSI_ACCOUNT_ID, 1, "DEF",        "Sales inducements deferred", 59),
        (DSI_ACCOUNT_ID, 1, "AMORT_IN",   "Amortisation charged to income", -105),
        (DSI_ACCOUNT_ID, 1, "AMORT_UNLK", "Amortisation – 2014 unlock",   -69),
        (DSI_ACCOUNT_ID, 3, "DEF",        "Sales inducements deferred", 20),
        (DSI_ACCOUNT_ID, 3, "AMORT_IN",   "Amortisation charged to income", -17),
        (DSI_ACCOUNT_ID, 3, "AMORT_UNLK", "Amortisation – 2014 unlock",   -28),
    ]

    # Generate *lots* of irrelevant movement rows for other accounts / years
    distractor_movements = []
    movement_codes = [
        ("ACCR", "Accrual adjustment"),
        ("REV",  "Revenue recognised"),
        ("PAY",  "Cash payment"),
        ("ADJ",  "Prior-period adjustment"),
    ]
    for acc_id in (101, 102, 103):
        for year_id in range(1, 5):
            for _ in range(random.randint(2, 5)):
                code, desc = random.choice(movement_codes)
                amt = random.randint(-150, 150)
                distractor_movements.append((acc_id, year_id, code, desc, amt))

    cur.executemany(
        """
        INSERT INTO movement_detail
            (account_id, year_id, movement_code, movement_desc, amount)
        VALUES (?, ?, ?, ?, ?);
        """,
        dsi_movements_true + distractor_movements,
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Orchestrator
# -----------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    # Ensure parent directory exists so that sqlite can create the file.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_reference_data(conn)
        insert_balance_snapshots(conn)
        insert_movement_details(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance DB for the DSI task.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the sqlite database file.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
