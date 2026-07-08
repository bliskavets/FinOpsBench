import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an *augmented* SQLite database that encodes the Clearwire proceeds / gain
information through a deeper, more relational schema (multiple tables &
metrics).  Several extra rows and metrics are added so that an agent has to
choose its path carefully.

Schema overview
===============
1. investments
   - id          INTEGER  PK
   - name        TEXT     Human-readable name (e.g. "Clearwire Corporation – Equity Sale")
   - category    TEXT     Very coarse asset type ("Equity divestiture", "M&A", ...)

2. transactions
   - id            INTEGER  PK
   - investment_id INTEGER  FK → investments.id
   - fiscal_year   INTEGER  e.g. 2013
   - tx_type       TEXT     Description such as "Sale", "Purchase", "Loan settlement"

3. transaction_metrics   (wide variety of key/value pairs per transaction)
   - id              INTEGER PK
   - transaction_id  INTEGER FK → transactions.id
   - metric          TEXT    e.g. "proceeds", "gain", "expenses", "tax", ...
   - amount_million  REAL    monetary value expressed in *millions*

Only the rows for metric = "proceeds" or "gain" are relevant to the final
answer, yet the DB also contains plenty of distractor metrics and unrelated
investments.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing tables for idempotency (useful during local iterations)
    cur.executescript(
        """
        DROP TABLE IF EXISTS transaction_metrics;
        DROP TABLE IF EXISTS transactions;
        DROP TABLE IF EXISTS investments;
        """
    )

    cur.executescript(
        """
        CREATE TABLE investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            tx_type TEXT NOT NULL,
            FOREIGN KEY (investment_id) REFERENCES investments(id)
        );

        CREATE TABLE transaction_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (transaction_id) REFERENCES transactions(id)
        );
        """
    )
    conn.commit()


def insert_clearwire(conn: sqlite3.Connection) -> None:
    """Insert the *ground-truth* Clearwire rows required for the task."""
    cur = conn.cursor()

    # 1️⃣ Insert the investment itself
    cur.execute(
        """
        INSERT INTO investments (name, category)
        VALUES (?, ?)
        """,
        ("Clearwire Corporation – Equity Sale", "Equity divestiture"),
    )
    clearwire_inv_id = cur.lastrowid

    # 2️⃣ Insert the single transaction that took place in FY-2013
    cur.execute(
        """
        INSERT INTO transactions (investment_id, fiscal_year, tx_type)
        VALUES (?, ?, ?)
        """,
        (clearwire_inv_id, 2013, "Sale"),
    )
    tx_id = cur.lastrowid

    # 3️⃣ Attach the *metrics* (proceeds + gain) that our final answer depends on
    metric_rows = [
        (tx_id, "proceeds", 470.0),  # in millions
        (tx_id, "gain", 439.0),
        # add a few irrelevant metrics to make things noisy
        (tx_id, "expenses", 12.5),
        (tx_id, "tax", 3.1),
    ]
    cur.executemany(
        """
        INSERT INTO transaction_metrics (transaction_id, metric, amount_million)
        VALUES (?,?,?)
        """,
        metric_rows,
    )
    conn.commit()


def insert_decoy_data(conn: sqlite3.Connection, n_investments: int = 5) -> None:
    """Populate the DB with *irrelevant* but realistic looking data."""
    cur = conn.cursor()
    categories = [
        "M&A", "Strategic investment", "Equity divestiture", "Debt instrument"
    ]
    tx_types = ["Acquisition", "Sale", "Loan issuance", "Loan settlement"]
    metrics = ["proceeds", "gain", "loss", "expenses", "tax"]

    for idx in range(n_investments):
        inv_name = f"Dummy Corp #{idx+1} – {random.choice(['Equity', 'Debt'])} Tx"
        cur.execute(
            "INSERT INTO investments (name, category) VALUES (?, ?)",
            (inv_name, random.choice(categories)),
        )
        inv_id = cur.lastrowid

        # 1–3 transactions per dummy investment
        for _ in range(random.randint(1, 3)):
            year = random.choice([2012, 2013, 2014, 2015])
            cur.execute(
                "INSERT INTO transactions (investment_id, fiscal_year, tx_type) VALUES (?,?,?)",
                (inv_id, year, random.choice(tx_types)),
            )
            tx_id = cur.lastrowid

            # Attach 2–4 metrics (some may coincide with the real ones)
            used_metrics = random.sample(metrics, random.randint(2, 4))
            rows = []
            for m in used_metrics:
                # random float between 1 and 500
                amount = round(random.uniform(1.0, 500.0), 1)
                rows.append((tx_id, m, amount))
            cur.executemany(
                "INSERT INTO transaction_metrics (transaction_id, metric, amount_million) VALUES (?,?,?)",
                rows,
            )
    conn.commit()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument("--db_path", help="Path where the SQLite DB will be written.")
    parser.add_argument("--output", help="Alias for --db_path (kept for compatibility).")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed for deterministic dummy data.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db_path = args.db_path or args.output or "synthetic_finance.db"

    # Ensure deterministic dummy data so that test runs are reproducible
    random.seed(args.seed)

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        insert_clearwire(conn)
        # sprinkle irrelevant data to increase complexity
        insert_decoy_data(conn, n_investments=12)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
