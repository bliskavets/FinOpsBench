import argparse
import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------
# Helper utilities
# ---------------------

def daterange(start: datetime, end: datetime, step_days: int = 1):
    """Yield datetimes from *start* to *end* (inclusive) separated by *step_days*."""
    delta = timedelta(days=step_days)
    current = start
    while current <= end:
        yield current
        current += delta

# ---------------------
# Synthetic data logic
# ---------------------

INDEX_NAMES = [
    "s&p 500 index",
    "applied materials",
    "rdg semiconductor composite index",
    "nasdaq composite",
    "dow jones industrial average",
]

BASE_START = datetime(2010, 10, 1)
BASE_END = datetime(2011, 10, 31)

# Key anchor points for the real answer (these MUST remain intact)
ANCHOR_VALUES = {
    # index_name : { date_iso : cumulative_value }
    "s&p 500 index": {
        "2010-10-31": 100.00,
        "2011-10-30": 108.09,
    }
}

random.seed(42)  # deterministic pseudo-random data so tests are reproducible


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS index_daily_values;
        DROP TABLE IF EXISTS index_metadata;

        CREATE TABLE index_metadata (
            index_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE index_daily_values (
            index_id         INTEGER NOT NULL,
            date             TEXT    NOT NULL,  -- ISO yyyy-mm-dd
            cumulative_value REAL    NOT NULL,
            PRIMARY KEY (index_id, date),
            FOREIGN KEY (index_id) REFERENCES index_metadata(index_id)
        );
        """
    )
    conn.commit()


def insert_indices(conn: sqlite3.Connection):
    cur = conn.cursor()
    for name in INDEX_NAMES:
        cur.execute("INSERT INTO index_metadata (name) VALUES (?)", (name,))
    conn.commit()


def get_index_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT index_id FROM index_metadata WHERE name = ?", (name,))
    row = cur.fetchone()
    assert row, f"Index {name} not found in metadata table."
    return int(row[0])


def generate_walk(start_val: float, days: int, daily_mu: float = 0.0003, daily_sigma: float = 0.004):
    """Very simple geometric Brownian-like walk (not rigorous, good enough for synthetic data)."""
    vals = [start_val]
    for _ in range(days):
        pct_change = random.gauss(daily_mu, daily_sigma)
        vals.append(vals[-1] * (1 + pct_change))
    return vals[1:]  # drop the original starting value


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Insert synthetic data for every index for every date in range
    total_days = (BASE_END - BASE_START).days

    for index_name in INDEX_NAMES:
        idx_id = get_index_id(conn, index_name)

        # pick a random starting cumulative value close to 100 ± 10
        start_val = 100 + random.uniform(-10, 10)

        # Produce a random walk
        walk_vals = generate_walk(start_val, total_days)

        # Insert the values in the DB
        for date_obj, val in zip(daterange(BASE_START, BASE_END), walk_vals):
            iso = date_obj.strftime("%Y-%m-%d")
            cur.execute(
                "INSERT INTO index_daily_values (index_id, date, cumulative_value) VALUES (?, ?, ?)",
                (idx_id, iso, round(val, 2)),
            )

    # 2) Overwrite / inject the authoritative anchor values that matter for the answer
    for index_name, date_map in ANCHOR_VALUES.items():
        idx_id = get_index_id(conn, index_name)
        for date_iso, true_val in date_map.items():
            cur.execute(
                "REPLACE INTO index_daily_values (index_id, date, cumulative_value) VALUES (?, ?, ?)",
                (idx_id, date_iso, true_val),
            )

    conn.commit()


# ---------------------
# Entry point
# ---------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file where the database will be stored (existing file will be overwritten)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure clean build

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_indices(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
