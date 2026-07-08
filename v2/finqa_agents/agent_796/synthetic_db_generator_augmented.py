import argparse
import sqlite3
from pathlib import Path
from datetime import date


def create_tables(conn: sqlite3.Connection):
    """Create a richer schema that captures multiple repurchase programs and
    individual daily (batched-per-month) transactions.  Additional tables that
    are not required to solve the task are also introduced to increase the
    search space for the agent.
    """
    cur = conn.cursor()

    # High-level authorisations by the board
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_programs (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            program_name  TEXT NOT NULL UNIQUE,
            authorized_musd REAL,               -- authorization in million USD
            approval_date TEXT                  -- ISO date string
        );
        """
    )

    # Individual market transactions executed under a concrete program
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id  INTEGER NOT NULL,
            trade_date  TEXT NOT NULL,     -- YYYY-MM-DD
            shares      INTEGER NOT NULL,
            price       REAL    NOT NULL,  -- price paid per share in USD
            FOREIGN KEY(program_id) REFERENCES repurchase_programs(id)
        );
        """
    )

    # Withheld-share clearing transactions (noise – not needed for the answer)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS withheld_share_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date    TEXT NOT NULL,
            shares      INTEGER NOT NULL,
            price       REAL NOT NULL
        );
        """
    )

    conn.commit()


def seed_programs(conn: sqlite3.Connection):
    """Insert three repurchase programs (2015, 2016, 2017)."""
    programs = [
        ("2015 share repurchase program", 300.0, "2015-02-10"),
        ("2016 share repurchase program", 300.0, "2016-02-10"),
        ("2017 share repurchase program", 300.0, "2017-02-10"),
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO repurchase_programs (program_name, authorized_musd, approval_date)
        VALUES (?, ?, ?);
        """,
        programs,
    )
    conn.commit()


def _get_program_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute(
        "SELECT id FROM repurchase_programs WHERE program_name = ?;", (name,)
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Program '{name}' not found after seeding.")
    return int(row[0])


def seed_transactions(conn: sqlite3.Connection):
    """Populate the repurchase_transactions and withheld_share_transactions tables."""
    p15 = _get_program_id(conn, "2015 share repurchase program")
    p16 = _get_program_id(conn, "2016 share repurchase program")
    p17 = _get_program_id(conn, "2017 share repurchase program")

    # Transactions that actually matter for the question (Oct-Dec 2016)
    important_txns = [
        (p16, "2016-10-15", 2_099_169, 22.28),
        (p16, "2016-11-15", 1_454_402, 22.79),
        (p16, "2016-12-15", 1_269_449, 23.93),
    ]

    # Additional 2016 transactions (noise – Q1/Q2/Q3)
    noise_2016 = [
        (p16, "2016-02-15", 500_000, 20.10),
        (p16, "2016-06-20", 750_000, 21.50),
        (p16, "2016-08-10", 600_000, 22.00),
    ]

    # Transactions for other years (noise)
    txns_2015 = [
        (p15, "2015-11-10", 1_200_000, 18.75),
        (p15, "2015-12-12", 900_000, 19.10),
    ]

    txns_2017 = [
        (p17, "2017-03-05", 1_100_000, 24.00),
        (p17, "2017-07-18", 1_400_000, 25.30),
    ]

    all_txns = important_txns + noise_2016 + txns_2015 + txns_2017

    conn.executemany(
        """
        INSERT INTO repurchase_transactions (program_id, trade_date, shares, price)
        VALUES (?, ?, ?, ?);
        """,
        all_txns,
    )

    # Withheld-share transactions for Q4-2016 (noise)
    withheld = [
        ("2016-11-16", 1_353, 0.0),
        ("2016-12-12", 10_749, 0.0),
    ]
    conn.executemany(
        "INSERT INTO withheld_share_transactions (txn_date, shares, price) VALUES (?, ?, ?);",
        withheld,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Overwrite any existing file to ensure a clean state on each run
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))

    create_tables(conn)
    seed_programs(conn)
    seed_transactions(conn)

    conn.close()


if __name__ == "__main__":
    main()
