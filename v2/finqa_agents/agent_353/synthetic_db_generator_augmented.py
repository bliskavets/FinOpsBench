import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime, timedelta

"""Synthetic DB generator (augmented version)
------------------------------------------------
This generator creates a richer schema compared with the basic version that
contained a single *index_values* table.  The augmented schema introduces
explicit *indices* and *valuations* tables, additional (irrelevant) indices,
extra dates, and random noise rows.  The correct answer can still be obtained
by looking-up the S&P 500 values for 2007-12-31 and 2012-12-31.
"""

# ---------------------------------------------------------------------------
# Static data that **are** relevant to our task
# ---------------------------------------------------------------------------
BASELINE_SERIES = {
    "valero common stock": {
        "2007-12-31": 100.00,
        "2008-12-31": 31.45,
        "2009-12-31": 25.09,
        "2010-12-31": 35.01,
        "2011-12-31": 32.26,
        "2012-12-31": 53.61,
    },
    "s&p 500": {
        "2007-12-31": 100.00,
        "2008-12-31": 63.00,
        "2009-12-31": 79.67,
        "2010-12-31": 91.67,
        "2011-12-31": 93.61,
        "2012-12-31": 108.59,
    },
    "old peer group": {
        "2007-12-31": 100.00,
        "2008-12-31": 80.98,
        "2009-12-31": 76.54,
        "2010-12-31": 88.41,
        "2011-12-31": 104.33,
        "2012-12-31": 111.11,
    },
    "new peer group": {
        "2007-12-31": 100.00,
        "2008-12-31": 66.27,
        "2009-12-31": 86.87,
        "2010-12-31": 72.84,
        "2011-12-31": 74.70,
        "2012-12-31": 76.89,
    },
}

# ---------------------------------------------------------------------------
# Augmented / Irrelevant synthetic data
# ---------------------------------------------------------------------------
EXTRA_INDICES = [
    ("crypto mega index", "crypto"),
    ("real-estate 300", "real-estate"),
    ("emerging mkts basket", "equity"),
    ("bond global agg", "fixed-income"),
]

RAND_START_DATE = datetime(2005, 1, 1)
RAND_END_DATE = datetime(2015, 12, 31)


def _daterange(start: datetime, end: datetime, step_days: int = 30):
    curr = start
    while curr <= end:
        yield curr
        curr += timedelta(days=step_days)


# ---------------------------------------------------------------------------
# Schema definitions
# ---------------------------------------------------------------------------
CREATE_SQL = {
    "indices": """
        CREATE TABLE IF NOT EXISTS indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );
    """,
    "valuations": """
        CREATE TABLE IF NOT EXISTS valuations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id INTEGER NOT NULL,
            valuation_date TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );
    """,
}

INSERT_INDEX = "INSERT INTO indices (name, category) VALUES (?, ?);"
INSERT_VALUATION = "INSERT INTO valuations (index_id, valuation_date, value) VALUES (?, ?, ?);"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _maybe_create_dir(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)


def _seed_extra_valuations(cur, index_id: int):
    """Populate an index with synthetic monthly values (noise)."""
    for date in _daterange(RAND_START_DATE, RAND_END_DATE, step_days=30):
        # random walk around 100 with some volatility
        noise_val = 100 + random.gauss(mu=0, sigma=20)
        cur.execute(INSERT_VALUATION, (index_id, date.strftime("%Y-%m-%d"), float(f"{noise_val:.2f}")))


# ---------------------------------------------------------------------------
# Main DB creation logic
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    _maybe_create_dir(Path(db_path))
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    for ddl in CREATE_SQL.values():
        cur.execute(ddl)

    # Insert baseline indices first (those relevant to the task)
    for idx_name in BASELINE_SERIES.keys():
        cur.execute(INSERT_INDEX, (idx_name.lower(), "equity"))

    # Insert extra / irrelevant indices
    for idx_name, category in EXTRA_INDICES:
        cur.execute(INSERT_INDEX, (idx_name.lower(), category))

    # Build mapping from index name to id to simplify inserts
    cur.execute("SELECT id, name FROM indices;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}  # name -> id

    # Insert valuations for baseline series
    for idx_name, series in BASELINE_SERIES.items():
        idx_id = id_map[idx_name.lower()]
        for date_str, value in series.items():
            cur.execute(INSERT_VALUATION, (idx_id, date_str, value))

    # Populate the extra indices with a lot of irrelevant noisy data
    for idx_name, _ in EXTRA_INDICES:
        idx_id = id_map[idx_name.lower()]
        _seed_extra_valuations(cur, idx_id)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()