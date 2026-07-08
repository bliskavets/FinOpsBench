"""synthetic_db_generator_augmented.py
-------------------------------------------------------------------
Creates a *richer* synthetic SQLite database that models equity related
transactions over multiple years.  Compared with the basic version, the
schema is normalised into several tables and is populated with a variety of
rows that are **not** needed to answer the target question.  This forces an
LLM-agent to (i) identify the correct tables, (ii) link foreign keys, and
(iii) filter out irrelevant data.

The information that *is* required to answer the question – beginning balance
and cancelled units for 2013 – is intentionally placed in the more verbose
structure below.

Schema (high-level)
-------------------
1. years
   id   INTEGER  PK
   year INTEGER  UNIQUE

2. transaction_types
   id   INTEGER  PK
   name TEXT     UNIQUE            -- e.g. 'balance_begin', 'cancelled', ...

3. stock_transactions
   id                  INTEGER PK
   year_id             INTEGER       REFERENCES years(id)
   transaction_type_id INTEGER       REFERENCES transaction_types(id)
   units               INTEGER       NOT NULL

4. (noise) employees & restricted_stock_grants – *irrelevant* to the answer
   and only serve as distraction.
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Helpers                                                                     #
###############################################################################

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create or open the SQLite database located at *db_path*."""
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    # Enforce foreign-key constraints
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create tables for the augmented dataset."""
    cur = conn.cursor()

    # Core tables ------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id   INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transaction_types (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_transactions (
            id                  INTEGER PRIMARY KEY,
            year_id             INTEGER NOT NULL,
            transaction_type_id INTEGER NOT NULL,
            units               INTEGER NOT NULL,
            FOREIGN KEY(year_id)             REFERENCES years(id),
            FOREIGN KEY(transaction_type_id) REFERENCES transaction_types(id)
        );
        """
    )

    # Noise tables -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS restricted_stock_grants (
            id          INTEGER PRIMARY KEY,
            employee_id INTEGER NOT NULL,
            year_id     INTEGER NOT NULL,
            units       INTEGER NOT NULL,
            vest_rate   REAL    NOT NULL,   -- percent per annum
            perf_based  INTEGER NOT NULL,   -- boolean 0/1
            FOREIGN KEY(employee_id) REFERENCES employees(id),
            FOREIGN KEY(year_id)     REFERENCES years(id)
        );
        """
    )

    conn.commit()


def populate_core_tables(conn: sqlite3.Connection) -> None:
    """Insert data that are *actually* useful + plenty of decoys."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. years table
    # ------------------------------------------------------------------
    years: List[int] = list(range(2010, 2016))  # 2010-2015 inclusive
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?);", [(y,) for y in years])

    # ------------------------------------------------------------------
    # 2. transaction_types table
    # ------------------------------------------------------------------
    tx_types: List[str] = [
        "balance_begin",
        "granted",
        "cancelled",
        "vested",
        "balance_end",
        "comp_expense",  # noise
        "fair_value",    # noise
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO transaction_types(name) VALUES (?);",
        [(t,) for t in tx_types],
    )

    # Helper maps for FK look-ups -------------------------------------
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM transaction_types;")
    tx_type_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. stock_transactions table
    # ------------------------------------------------------------------
    records: List[Tuple[int, int, int]] = []  # (year_id, tx_type_id, units)

    random.seed(42)

    for y in years:
        yid = year_id_map[y]

        # Synthetic beginning balances & cancelled figures
        if y == 2013:
            bal_begin = 2_804_901
            cancelled = 3_267
        elif y == 2012:
            bal_begin = 2_912_456
            cancelled = 200_284
        elif y == 2011:
            bal_begin = 2_728_290
            cancelled = 1_167
        else:  # completely random but plausible for other years
            bal_begin = random.randint(2_500_000, 3_500_000)
            cancelled = random.randint(1_000, 250_000)

        bal_end   = bal_begin - cancelled + random.randint(-50_000, 50_000)
        granted   = random.randint(50_000, 400_000)
        vested    = random.randint(20_000, 500_000)
        comp_exp  = random.randint(5_000_000, 30_000_000)  # noise
        fair_val  = random.randint(7_000_000, 25_000_000)  # noise

        # Append mandatory records (actual + distractors)
        records.extend(
            [
                (yid, tx_type_id_map["balance_begin"], bal_begin),
                (yid, tx_type_id_map["cancelled"],     cancelled),
                (yid, tx_type_id_map["balance_end"],   bal_end),
                (yid, tx_type_id_map["granted"],       granted),
                (yid, tx_type_id_map["vested"],        vested),
                (yid, tx_type_id_map["comp_expense"],  comp_exp),
                (yid, tx_type_id_map["fair_value"],    fair_val),
            ]
        )

    cur.executemany(
        """
        INSERT INTO stock_transactions(year_id, transaction_type_id, units)
        VALUES (?, ?, ?);
        """,
        records,
    )

    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection) -> None:
    """Fill the noise tables with random (irrelevant) data."""
    cur = conn.cursor()

    # employees
    names = [
        "Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Hank",
    ]
    cur.executemany(
        "INSERT INTO employees(name) VALUES (?);",
        [(n,) for n in names],
    )

    # Map helpers
    cur.execute("SELECT id, year FROM years;")
    year_ids = [row for row in cur.fetchall()]
    cur.execute("SELECT id FROM employees;")
    emp_ids = [row[0] for row in cur.fetchall()]

    # random restricted_stock_grants
    grant_rows = []
    for _ in range(100):
        emp_id  = random.choice(emp_ids)
        year_id = random.choice(year_ids)[0]
        units   = random.randint(1_000, 50_000)
        vest_rt = round(random.uniform(0.1, 0.35), 2)
        perf    = random.choice([0, 1])
        grant_rows.append((emp_id, year_id, units, vest_rt, perf))

    cur.executemany(
        """
        INSERT INTO restricted_stock_grants
              (employee_id, year_id, units, vest_rate, perf_based)
        VALUES (?, ?, ?, ?, ?);
        """,
        grant_rows,
    )

    conn.commit()

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    conn: sqlite3.Connection = create_connection(db_path)
    try:
        create_schema(conn)
        populate_core_tables(conn)
        populate_noise_tables(conn)
        print(f"Augmented synthetic database created at: {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
