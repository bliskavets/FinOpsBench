import argparse
import os
import random
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
This **augmented** generator builds a noisier, multi-table SQLite database that
still encodes the critical contractual-obligation information needed for the
question:
    "What percentage of total aggregate contractual obligations is composed of
    long-term debt?"

Key ideas that add complexity (while keeping the answer reachable):
1.   Obligation data are *vertically* split across three tables:
       • obligations_meta          – id → human-readable name, flags, group
       • obligation_amounts        – id → aggregate amount (one row per id)
       • obligation_time_buckets   – id → (<bucket>, amount) pairs

2.   Several **distractor** obligations are inserted. They look legitimate but
     are flagged `include_in_total = 0`, so they *must not* be counted when an
     agent reconstructs the grand total (unless it simply uses the pre-made
     ‘total’ row).

3.   Irrelevant tables (`companies`, `transactions`) are created to further
     disguise the direct path to the answer.

The correct path (used later by tools_augmented.py) is:
    obligations_meta   → id for "long-term debt"  ➜
    obligation_amounts → numeric amount            ➜
    obligations_meta   → id for "total"           ➜
    obligation_amounts → grand total              ➜ percentage computation.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def execute_script(conn: sqlite3.Connection, sql: str):
    cur = conn.cursor()
    cur.executescript(sql)
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    ddl = """
    DROP TABLE IF EXISTS obligations_meta;
    DROP TABLE IF EXISTS obligation_amounts;
    DROP TABLE IF EXISTS obligation_time_buckets;
    DROP TABLE IF EXISTS companies;
    DROP TABLE IF EXISTS transactions;

    /*
     * Meta table – one row per contractual-obligation item.
     * include_in_total: 1 → should contribute to calculated grand total
     *                    0 → informational / distractor only
     */
    CREATE TABLE obligations_meta (
        item_id            INTEGER PRIMARY KEY,
        name               TEXT UNIQUE NOT NULL,
        obligation_group   TEXT NOT NULL,
        include_in_total   INTEGER NOT NULL CHECK (include_in_total IN (0,1))
    );

    /* Aggregate dollar amount for each obligation type (values in millions). */
    CREATE TABLE obligation_amounts (
        item_id     INTEGER NOT NULL,
        amount      REAL    NOT NULL,
        currency    TEXT    DEFAULT 'USD',
        as_of       DATE    NOT NULL,
        FOREIGN KEY (item_id) REFERENCES obligations_meta(item_id)
    );

    /* Time-bucket breakdown for each obligation (optional). */
    CREATE TABLE obligation_time_buckets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        bucket  TEXT    NOT NULL,   -- e.g. '<1y', '1-3y', '3-5y', '>5y'
        amount  REAL    NOT NULL,
        FOREIGN KEY (item_id) REFERENCES obligations_meta(item_id)
    );

    /* Completely unnecessary tables – red herrings for the agent. */
    CREATE TABLE companies (
        company_id INTEGER PRIMARY KEY,
        ticker     TEXT,
        name       TEXT
    );

    CREATE TABLE transactions (
        id INTEGER PRIMARY KEY,
        company_id INTEGER,
        txn_date DATE,
        description TEXT,
        amount REAL,
        FOREIGN KEY (company_id) REFERENCES companies(company_id)
    );
    """
    execute_script(conn, ddl)


def insert_contractual_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Contractual obligation items (id, name, group, include_in_total)
    items = [
        (1, "long-term debt",        "contractual", 1),
        (2, "fixed rate interest",    "contractual", 1),
        (3, "operating leases",       "contractual", 1),
        (4, "purchase obligations",   "contractual", 1),
        (99, "total",                 "summary",     0),  # special row
        # -------- distractors that SHOULD NOT be counted ------------
        (100, "maintenance capex commitments", "contractual", 0),
        (101, "advertising obligations",        "contractual", 0),
    ]
    cur.executemany(
        "INSERT INTO obligations_meta VALUES (?,?,?,?)",
        items,
    )

    today = date(2010, 12, 31).isoformat()

    # Aggregate amounts (in millions)
    amounts = [
        (1, 261.0, today),
        (2, 22.4,  today),
        (3, 30.2,  today),
        (4, 45.5,  today),
        (99, 359.1, today),
        # distractors – arbitrary values
        (100, 15.3, today),
        (101, 7.8,  today),
    ]
    cur.executemany(
        "INSERT INTO obligation_amounts (item_id, amount, as_of) VALUES (?,?,?)",
        amounts,
    )

    # Bucketed breakdown for the four real categories (values in millions)
    buckets = [
        # long-term debt
        (1, "<1y", 18.6),
        (1, "1-3y", 181.2),
        (1, "3-5y", 29.2),
        (1, ">5y", 32.0),
        # fixed rate interest
        (2, "<1y", 6.1),
        (2, "1-3y", 9.0),
        (2, "3-5y", 5.1),
        (2, ">5y", 2.2),
        # operating leases
        (3, "<1y", 7.2),
        (3, "1-3y", 7.9),
        (3, "3-5y", 5.4),
        (3, ">5y", 9.7),
        # purchase obligations (all due <1y)
        (4, "<1y", 45.5),
    ]
    cur.executemany(
        "INSERT INTO obligation_time_buckets (item_id, bucket, amount) VALUES (?,?,?)",
        buckets,
    )

    # Insert some random rows into the red-herring tables
    cur.execute("INSERT INTO companies VALUES (1,'XYZ','XYZ Industries')")
    for i in range(20):
        cur.execute(
            "INSERT INTO transactions (company_id, txn_date, description, amount) VALUES (1, ?, ?, ?)",
            (date(2010, random.randint(1, 12), random.randint(1, 28)).isoformat(),
             f'Random txn {i+1}',
             round(random.uniform(-5, 5), 2))
        )

    conn.commit()


def build_augmented_db(db_path: str):
    # Ensure directory exists (sqlite will create file itself)
    if os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_contractual_data(conn)
        print(f"Augmented synthetic DB successfully written to {db_path}")
    finally:
        conn.close()


###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
