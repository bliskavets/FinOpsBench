import argparse
import sqlite3
from typing import List, Tuple

"""
Corrected synthetic_db_generator_augmented.py
===========================================
This **fixed** version addresses the runtime KeyError that occurred because the
bucket name ``"total"`` was referenced in the data-population routine but never
inserted into the ``commitment_buckets`` table.  We simply add the missing
row (bucket_name = "total") to the bucket list so that look-ups succeed.
All other logic remains unchanged.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_script(conn: sqlite3.Connection, sql: str):
    """Execute a multi-statement SQL script inside a transaction."""
    cur = conn.cursor()
    cur.executescript(sql)
    conn.commit()


def _insert_many(conn: sqlite3.Connection, stmt: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(stmt, rows)
    conn.commit()

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS commitment_categories (
        id          INTEGER PRIMARY KEY,
        name        TEXT UNIQUE NOT NULL,
        long_desc   TEXT
    );

    CREATE TABLE IF NOT EXISTS commitment_buckets (
        id            INTEGER PRIMARY KEY,
        bucket_name   TEXT UNIQUE NOT NULL,
        horizon_yrs   INTEGER           -- helper (e.g. 1, 2, 5, 999)
    );

    CREATE TABLE IF NOT EXISTS commitment_amounts (
        id           INTEGER PRIMARY KEY,
        category_id  INTEGER NOT NULL,
        bucket_id    INTEGER NOT NULL,
        amount_mn    REAL NOT NULL,
        FOREIGN KEY (category_id) REFERENCES commitment_categories(id),
        FOREIGN KEY (bucket_id)   REFERENCES commitment_buckets(id)
    );
    """
    _exec_script(conn, schema_sql)

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def populate_reference_data(conn: sqlite3.Connection):
    """Insert reference and distractor data needed for the environment."""

    # 1) Buckets – **added the missing "total" bucket**
    bucket_rows = [
        ("2015", 1),
        ("2016", 2),
        ("2017", 3),
        ("2018", 4),
        ("2019", 5),
        ("after_2019", 999),  # >5-year bucket
        ("total", None),      # <-- FIX: bucket used for row totals
        # distractors
        ("2020", 6),
        ("after_2024", 9999),
    ]
    _insert_many(
        conn,
        "INSERT OR IGNORE INTO commitment_buckets (bucket_name, horizon_yrs) VALUES (?, ?);",
        bucket_rows,
    )

    # 2) Categories – both relevant and irrelevant
    category_rows = [
        ("credit facilities", "Unused revolving credit capacity."),
        ("receivables securitization facility", "Asset-backed programme."),
        ("guarantees", "Contingent guarantee obligations."),
        ("standby letters of credit", "Off-balance sheet standby L/Cs."),
        ("total commercial commitments", "Aggregated line used in MD&A tables."),
        # distractors
        ("operating leases", "Future minimum lease payments."),
        ("purchase obligations", "Commitments to purchase goods/services."),
    ]
    _insert_many(
        conn,
        "INSERT OR IGNORE INTO commitment_categories (name, long_desc) VALUES (?, ?);",
        category_rows,
    )

    # Helper dictionaries
    cur = conn.cursor()
    cur.execute("SELECT id, bucket_name FROM commitment_buckets;")
    bucket_map = {name: bid for bid, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM commitment_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # 3) Amounts
    amount_rows: List[Tuple[int, int, float]] = []

    def add(cat: str, bucket: str, amt: float):
        amount_rows.append((cat_map[cat], bucket_map[bucket], amt))

    # Core disclosure categories --------------------------------------------------
    add("credit facilities", "2015", 0)
    add("credit facilities", "2016", 0)
    add("credit facilities", "2017", 0)
    add("credit facilities", "2018", 0)
    add("credit facilities", "2019", 1700)
    add("credit facilities", "after_2019", 0)
    add("credit facilities", "total", 1700)

    add("receivables securitization facility", "2017", 650)
    add("receivables securitization facility", "total", 650)

    add("guarantees", "2015", 12)
    add("guarantees", "2016", 26)
    add("guarantees", "2017", 10)
    add("guarantees", "2018", 11)
    add("guarantees", "2019", 8)
    add("guarantees", "after_2019", 15)
    add("guarantees", "total", 82)

    add("standby letters of credit", "2015", 34)
    add("standby letters of credit", "2016", 6)
    add("standby letters of credit", "total", 40)

    # Row needed for the computation ------------------------------------------------
    add("total commercial commitments", "2015", 46)
    add("total commercial commitments", "2016", 32)
    add("total commercial commitments", "2017", 660)
    add("total commercial commitments", "2018", 11)
    add("total commercial commitments", "2019", 1708)
    add("total commercial commitments", "after_2019", 15)
    add("total commercial commitments", "total", 2472)

    # Distractor categories ---------------------------------------------------------
    import random
    random.seed(42)
    distractor_cats = [
        "operating leases",
        "purchase obligations",
    ]
    distractor_buckets = [
        "2015",
        "2016",
        "2017",
        "2018",
        "2019",
        "after_2019",
    ]
    for dc in distractor_cats:
        total_val = 0.0
        for b in distractor_buckets:
            amt = random.randint(50, 500)
            add(dc, b, amt)
            total_val += amt
        add(dc, "total", total_val)

    # ---------------------------------------------------------------------------
    _insert_many(
        conn,
        "INSERT INTO commitment_amounts (category_id, bucket_id, amount_mn) VALUES (?, ?, ?);",
        amount_rows,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (corrected)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
