import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** version of the synthetic database generator makes the schema
considerably richer than the minimal one used in the earlier steps.  The goal
is to force an agent to take a multi-hop path (via PROGRAMS ➜ BATCHES ➜ date
filters ➜ aggregations) to get the correct Q1-2008 average repurchase price.

Key design choices for added complexity:

1.  The original single-row "repurchases" table is still present, but for
    Q1-2008 it contains a **slightly wrong** share count (4.25 MM instead of
    4.30 MM).  Agents that take the too-easy road will arrive at an incorrect
    answer (≈ $38.50), while the proper path via `repurchase_batches` yields the
    true value ($38.07).
2.  The detailed executions are split across three monthly batches inside the
    quarter, with per-row costs expressed in absolute USD.
3.  Additional programs, quarters and batches are inserted to provide noise.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop if they already exist so the generator is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS programs;
        DROP TABLE IF EXISTS repurchase_batches;
        DROP TABLE IF EXISTS repurchases;
        """
    )

    # High-level authorisation programmes
    cur.execute(
        """
        CREATE TABLE programs (
            program_id INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            announcement_date TEXT NOT NULL,   -- ISO-8601 yyyy-mm-dd
            authorization_million REAL NOT NULL
        );
        """
    )

    # Fine-grained batches (each individual execution)
    cur.execute(
        """
        CREATE TABLE repurchase_batches (
            batch_id    INTEGER PRIMARY KEY,
            program_id  INTEGER NOT NULL,
            execution_date TEXT NOT NULL,      -- ISO-8601 yyyy-mm-dd
            shares       INTEGER NOT NULL,     -- absolute # of shares
            total_cost   REAL NOT NULL,        -- absolute USD spent
            FOREIGN KEY(program_id) REFERENCES programs(program_id)
        );
        """
    )

    # Legacy aggregated table kept for backward compatibility / distraction
    cur.execute(
        """
        CREATE TABLE repurchases (
            id INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter TEXT NOT NULL,
            shares_million REAL NOT NULL,
            cost_million   REAL NOT NULL,
            note TEXT
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

def seed_programs(conn):
    programs = [
        (1, "$1.5 B Authorisation – Feb 2007", "2007-02-15", 1500.0),
        (2, "$1.5 B Authorisation – Feb 2008", "2008-02-20", 1500.0),
    ]
    conn.executemany(
        "INSERT INTO programs (program_id, name, announcement_date, authorization_million)"
        " VALUES (?, ?, ?, ?);",
        programs,
    )
    conn.commit()


def _add_batch(cur, program_id: int, date_str: str, shares: int, price_per_share: float):
    """Utility to insert a batch row computing the total cost automatically."""
    total_cost = round(shares * price_per_share, 2)
    cur.execute(
        "INSERT INTO repurchase_batches (program_id, execution_date, shares, total_cost)"
        " VALUES (?, ?, ?, ?);",
        (program_id, date_str, shares, total_cost),
    )


def seed_batches(conn):
    cur = conn.cursor()

    # ---------------------------
    # 1️⃣  Batches for Q4-2007
    # ---------------------------
    _add_batch(cur, 1, "2007-10-16", 3_493_426, 43.30)
    _add_batch(cur, 1, "2007-11-12", 2_891_719, 44.16)
    _add_batch(cur, 1, "2007-12-10", 2_510_425, 44.20)

    # ---------------------------
    # 2️⃣  Batches for Q1-2008  (THE PERIOD OF INTEREST)
    # ---------------------------
    _add_batch(cur, 1, "2008-01-15", 1_500_000, 37.80)
    _add_batch(cur, 1, "2008-02-12", 1_400_000, 37.29)
    _add_batch(cur, 1, "2008-03-25", 1_400_000, 39.14)

    # ---------------------------
    # 3️⃣  Noise – other quarters / programmes
    # ---------------------------
    _add_batch(cur, 2, "2008-04-11", 1_200_000, 41.05)  # Q2-2008
    _add_batch(cur, 2, "2008-05-20", 900_000, 42.77)
    _add_batch(cur, 2, "2008-06-15", 1_000_000, 40.45)
    _add_batch(cur, 2, "2009-01-09", 800_000, 32.10)     # Q1-2009

    conn.commit()


def seed_aggregated_legacy(conn):
    """Insert legacy aggregated rows.  NOTE: Intentionally puts *incorrect*
    share count for Q1-2008 to act as a decoy for agents who blindly trust
    the simpler table.
    """
    rows = [
        (2007, "Q4", 8.89557, 385.10, "Accurate aggregation for Q4-2007"),
        (2008, "Q1", 4.25,     163.70, "Rounded estimate pulled from early draft – NOT authoritative"),
        (2008, "Q2", 3.10,     140.20, "Placeholder / noise"),
    ]
    conn.executemany(
        "INSERT INTO repurchases (fiscal_year, fiscal_quarter, shares_million, cost_million, note)"
        " VALUES (?, ?, ?, ?, ?);",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always re-create from scratch

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)
        seed_programs(conn)
        seed_batches(conn)
        seed_aggregated_legacy(conn)

    print(f"[INFO] Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
