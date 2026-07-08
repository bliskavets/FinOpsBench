import argparse
import random
import sqlite3
from datetime import datetime, timedelta

"""
Corrected synthetic_db_generator_augmented.py
============================================
This file fixes the runtime error that occurred in the previous version of the
augmented DB generator ( OperationalError: *no such column: entity_id* ).  The
root-cause was that the CREATE INDEX statement referencing `entity_id` was
executed *before* the `cumulative_values` table definition had actually been
committed inside the same executescript block on some SQLite versions.  To make
sure the schema is created in a rock-solid order we now:

1.  Execute the **table creation** statements first.
2.  Commit them.
3.  Execute the **index creation** statements afterwards.

No other functional changes were required, but while we were here a few minor
clean-ups were applied:
• Enabled foreign-key support (`PRAGMA foreign_keys = ON`).
• Added type hints for better readability.
• Wrapped DDL/DML blocks in small helper functions to keep concerns separated.
"""

# ---------------------------------------------------------------------------
# Core synthetic data needed for the Apple 5-year return calculation + noise
# ---------------------------------------------------------------------------
ENTITY_DEFINITIONS = [
    ("Apple Inc.", "AAPL", "company", "Technology Hardware"),
    ("S&P 500", None, "index", "Broad Market"),
    ("S&P Computer Hardware", None, "index", "Sector Index"),
    ("Dow Jones US Technology", None, "index", "Sector Index"),

    # Noise entities
    ("Orange Corp.", "ORNG", "company", "Food & Beverages"),
    ("Pear Technologies", "PEAR", "company", "Consumer Electronics"),
    ("ACME Global", "ACME", "company", "Conglomerate"),
    ("Russell 2000", None, "index", "Broad Market"),
]

CRITICAL_VALUES = [
    # --- Apple Inc. ---
    ("Apple Inc.", "2006-09-30", 100.0),
    ("Apple Inc.", "2007-09-30", 199.0),
    ("Apple Inc.", "2008-09-30", 148.0),
    ("Apple Inc.", "2009-09-30", 241.0),
    ("Apple Inc.", "2010-09-30", 369.0),
    ("Apple Inc.", "2011-09-30", 495.0),

    # --- Indices (for completeness / potential future tasks) ---
    ("S&P 500", "2006-09-30", 100.0),
    ("S&P 500", "2007-09-30", 116.0),
    ("S&P 500", "2008-09-30", 91.0),
    ("S&P 500", "2009-09-30", 85.0),
    ("S&P 500", "2010-09-30", 93.0),
    ("S&P 500", "2011-09-30", 94.0),

    ("S&P Computer Hardware", "2006-09-30", 100.0),
    ("S&P Computer Hardware", "2007-09-30", 148.0),
    ("S&P Computer Hardware", "2008-09-30", 124.0),
    ("S&P Computer Hardware", "2009-09-30", 147.0),
    ("S&P Computer Hardware", "2010-09-30", 174.0),
    ("S&P Computer Hardware", "2011-09-30", 197.0),

    ("Dow Jones US Technology", "2006-09-30", 100.0),
    ("Dow Jones US Technology", "2007-09-30", 123.0),
    ("Dow Jones US Technology", "2008-09-30", 94.0),
    ("Dow Jones US Technology", "2009-09-30", 104.0),
    ("Dow Jones US Technology", "2010-09-30", 117.0),
    ("Dow Jones US Technology", "2011-09-30", 120.0),
]

# Noise parameters
NOISE_YEARS = range(2000, 2023)
NOISE_ENTITIES = [
    ent[0]
    for ent in ENTITY_DEFINITIONS
    if ent[0]
    not in {
        "Apple Inc.",
        "S&P 500",
        "S&P Computer Hardware",
        "Dow Jones US Technology",
    }
]

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor) -> None:
    """Create the *tables only*.  Indexes are created in a follow-up step."""
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS entities (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            ticker  TEXT,             -- NULL for indices
            type    TEXT NOT NULL,    -- 'company' | 'index'
            sector  TEXT
        );

        CREATE TABLE IF NOT EXISTS cumulative_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id  INTEGER NOT NULL,
            date       TEXT NOT NULL,      -- ISO YYYY-MM-DD
            basis_val  REAL NOT NULL,      -- Cum. value on $100 basis
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );

        -- ---------- Distraction tables (not required for the answer) ----------
        CREATE TABLE IF NOT EXISTS daily_prices (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id  INTEGER NOT NULL,
            date       TEXT NOT NULL,
            close      REAL NOT NULL,
            volume     INTEGER,
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );

        CREATE TABLE IF NOT EXISTS dividends (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            ex_date     TEXT NOT NULL,
            record_date TEXT,
            pay_date    TEXT,
            amount      REAL NOT NULL,
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );
        """
    )


def create_indexes(cur: sqlite3.Cursor) -> None:
    """Create indices *after* tables exist to eliminate order-related errors."""
    cur.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_entities_name            ON entities(name);
        CREATE INDEX IF NOT EXISTS idx_cumval_entity_date       ON cumulative_values(entity_id, date);
        CREATE INDEX IF NOT EXISTS idx_daily_prices_entity_date ON daily_prices(entity_id, date);
        """
    )

# ---------------------------------------------------------------------------
# Data insertion helpers
# ---------------------------------------------------------------------------

def insert_entities(cur: sqlite3.Cursor) -> dict:
    cur.executemany(
        "INSERT OR IGNORE INTO entities(name, ticker, type, sector) VALUES (?,?,?,?);",
        ENTITY_DEFINITIONS,
    )
    cur.execute("SELECT id, name FROM entities;")
    return {name: ent_id for ent_id, name in cur.fetchall()}


def insert_critical_values(cur: sqlite3.Cursor, name2id: dict) -> None:
    rows = [(name2id[n], d, v) for n, d, v in CRITICAL_VALUES]
    cur.executemany(
        "INSERT INTO cumulative_values(entity_id, date, basis_val) VALUES (?,?,?);",
        rows,
    )


def insert_noise_cum_values(cur: sqlite3.Cursor, name2id: dict) -> None:
    random.seed(42)
    rows = []
    for ent_name in NOISE_ENTITIES:
        ent_id = name2id[ent_name]
        base_val = random.uniform(50, 150)
        for yr in NOISE_YEARS:
            date_iso = f"{yr}-09-30"
            base_val = max(10.0, base_val + random.gauss(0, 15))
            rows.append((ent_id, date_iso, round(base_val, 2)))
    cur.executemany(
        "INSERT INTO cumulative_values(entity_id, date, basis_val) VALUES (?,?,?);",
        rows,
    )


def insert_noise_daily_prices(cur: sqlite3.Cursor, name2id: dict) -> None:
    random.seed(2024)
    end_dt = datetime(2022, 12, 31)
    chosen = random.sample(list(name2id.values()), k=min(4, len(name2id)))
    for ent_id in chosen:
        price = random.uniform(20, 500)
        for _ in range(60):  # ~3 months of trading days
            end_dt -= timedelta(days=1)
            if end_dt.weekday() >= 5:
                continue  # skip weekends
            price = max(1.0, price + random.gauss(0, 5))
            volume = random.randint(50_000, 5_000_000)
            cur.execute(
                "INSERT INTO daily_prices(entity_id, date, close, volume) VALUES (?,?,?,?);",
                (ent_id, end_dt.strftime("%Y-%m-%d"), round(price, 2), volume),
            )


def insert_noise_dividends(cur: sqlite3.Cursor, name2id: dict) -> None:
    random.seed(99)
    for ent_name in ("Orange Corp.", "Pear Technologies"):
        ent_id = name2id[ent_name]
        for yr in range(2018, 2023):
            ex_dt = f"{yr}-06-15"
            record_dt = f"{yr}-06-18"
            pay_dt = f"{yr}-07-01"
            amount = round(random.uniform(0.1, 1.5), 2)
            cur.execute(
                """
                INSERT INTO dividends(entity_id, ex_date, record_date, pay_date, amount)
                VALUES (?,?,?,?,?);
                """,
                (ent_id, ex_dt, record_dt, pay_dt, amount),
            )

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main(db_path: str) -> None:  # pragma: no cover
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        cur = conn.cursor()

        # 1️⃣  Schema
        create_tables(cur)
        conn.commit()  # make sure tables exist before indices
        create_indexes(cur)
        conn.commit()

        # 2️⃣  Data population
        name2id = insert_entities(cur)
        insert_critical_values(cur, name2id)
        insert_noise_cum_values(cur, name2id)
        insert_noise_daily_prices(cur, name2id)
        insert_noise_dividends(cur, name2id)
        conn.commit()
    finally:
        conn.close()
    print(f"Augmented synthetic database created at {db_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
