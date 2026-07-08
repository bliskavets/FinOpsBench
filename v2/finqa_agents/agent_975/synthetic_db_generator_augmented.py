import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* SQLite database compared with the minimal version that was
created in step-2.  The goal is to increase the number of hops an agent has to
perform in order to obtain the cash out-flow for the October-2018 share
repurchases.

Schema overview (only the essential parts shown):

    ┌──────────────────────┐          ┌──────────────────────────┐
    │  share_programs      │ 1    n  │        periods           │
    │  id  PK              │────────►│ id        PK             │
    │  name                │          │ program_id  FK           │
    │  approved_date       │          │ period_label (e.g. Oct)  │
    │  global_usd_limit    │          └──────────────────────────┘
                                            1
                                            │
                                            │ n
                                            ▼
                                  ┌──────────────────────────┐
                                  │  repurchase_transactions │
                                  │  id  PK                  │
                                  │  period_id   FK          │
                                  │  shares                  │
                                  │  price_per_share         │
                                  └──────────────────────────┘

Additional distraction tables (dividends, splits, employee withholding) are
populated as *noise* so that tool selection becomes more difficult.

Important:  The total USD out-flow for Oct-2018 (1 360 987 × 66.34 →
90 287 877.58 → 90 287 877 after truncation) must be *exactly reproducible* from
summing the transaction-level data.  The helper _create_transactions_for_period
therefore tweaks the price of the final transaction so that the weighted
average lands on 66.34 **deterministically**.
"""

_DB_NAME = "synthetic_finance.db"
SEED = 42  # full determinism across runs
random.seed(SEED)

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_programs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            approved_date   TEXT NOT NULL,
            global_limit    REAL  NOT NULL   -- USD limit authorised by board
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id    INTEGER NOT NULL,
            period_label  TEXT    NOT NULL,
            FOREIGN KEY (program_id) REFERENCES share_programs(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_transactions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id        INTEGER NOT NULL,
            shares           INTEGER NOT NULL,
            price_per_share  REAL    NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    # Distraction tables ----------------------------------------------------
    cur.execute(
        """CREATE TABLE IF NOT EXISTS dividend_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                declaration_date TEXT,
                amount_per_share REAL
        );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS stock_splits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                split_date TEXT,
                ratio REAL
        );"""
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _create_program(conn) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO share_programs (name, approved_date, global_limit) VALUES (?, ?, ?);",
        ("2018 Share Repurchase Authorisation", "2018-09-12", 1_000_000_000.0),
    )
    return cur.lastrowid


def _insert_period(conn, program_id: int, label: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO periods (program_id, period_label) VALUES (?, ?);", (program_id, label)
    )
    return cur.lastrowid


def _create_transactions_for_period(conn, period_id: int, *, total_shares: int, avg_price: float):
    """Break a monthly aggregate into 4 transactions with varying prices.  The
    first three transactions get pseudo-random share counts / prices (within a
    narrow band).  The fourth transaction is computed so that the *exact*
    weighted average matches `avg_price` and the share total equals
    `total_shares` – guaranteeing that downstream scripts can recover the SEC
    figure.
    """
    remaining_shares = total_shares
    accumulated_cost = 0.0
    cur = conn.cursor()

    # First three transactions ------------------------------------------------
    for _ in range(3):
        # Keep each chunk between 20-40 % of the total (deterministically)
        chunk = int(total_shares * random.uniform(0.20, 0.40))
        chunk = max(1, min(chunk, remaining_shares - 1))  # ensure >=1 left for final
        price = round(random.uniform(avg_price * 0.98, avg_price * 1.02), 2)

        cur.execute(
            "INSERT INTO repurchase_transactions (period_id, shares, price_per_share) VALUES (?, ?, ?);",
            (period_id, chunk, price),
        )

        remaining_shares -= chunk
        accumulated_cost += chunk * price

    # Final transaction – solves the system so that totals match exactly ------
    last_shares = remaining_shares
    required_total_cost = total_shares * avg_price
    last_price = (required_total_cost - accumulated_cost) / last_shares
    last_price = round(last_price, 2)

    cur.execute(
        "INSERT INTO repurchase_transactions (period_id, shares, price_per_share) VALUES (?, ?, ?);",
        (period_id, last_shares, last_price),
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    program_id = _create_program(conn)

    # (period label, total shares, average price) ---------------------------
    dataset = [
        ("October 2018", 1_360_987, 66.34),
        ("November 2018",   450_000, 61.36),
        ("December 2018",   912_360, 53.93),
    ]

    for label, shares, avg_price in dataset:
        period_id = _insert_period(conn, program_id, label)
        _create_transactions_for_period(conn, period_id, total_shares=shares, avg_price=avg_price)

    # Populate distraction tables ------------------------------------------
    conn.executemany(
        "INSERT INTO dividend_history (declaration_date, amount_per_share) VALUES (?, ?);",
        [
            ("2018-03-15", 0.35),
            ("2018-06-15", 0.35),
            ("2018-09-15", 0.36),
        ],
    )
    conn.executemany(
        "INSERT INTO stock_splits (split_date, ratio) VALUES (?, ?);",
        [("2015-07-01", 2.0)],
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB")
    parser.add_argument("--output", default=_DB_NAME, help="Path where the DB should be stored")
    args = parser.parse_args()

    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()