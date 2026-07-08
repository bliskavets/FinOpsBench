import argparse
import os
import random
import sqlite3
from datetime import datetime

# ----------------------------------------------------------------------------
# Synthetic (augmented) database generator
# ----------------------------------------------------------------------------
# Compared with the basic version, the augmented DB introduces a richer schema
# and plenty of distracting data so that reaching the useful records requires
# several hops (resolving an index id, then looking-up the value, etc.).
# ----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"


# Key dates we actually need for the evaluation task
IMPORTANT_DATES = [
    "2009-01-03",
    "2010-01-02",
]

# Truthful index values that must be present (taken from the original table)
GROUND_TRUTH_INDEX_VALUES = {
    "NASDAQ Composite": {
        "2009-01-03": 100.00,
        "2010-01-02": 139.32,
        "2011-01-01": 164.84,
        "2011-12-31": 167.06,
        "2012-12-29": 187.66,
    },
    "Cadence Design Systems Inc.": {
        "2009-01-03": 100.00,
        "2010-01-02": 155.99,
        "2011-01-01": 215.10,
        "2011-12-31": 270.83,
        "2012-12-29": 350.00,
    },
    "S&P 400 Information Technology": {
        "2009-01-03": 100.00,
        "2010-01-02": 151.58,
        "2011-01-01": 198.02,
        "2011-12-31": 174.88,
        "2012-12-29": 201.26,
    },
}

# Additional, purely distractive indexes (random numbers will be generated)
DISTRACTOR_INDEXES = [
    "Dow Jones Industrial Average",
    "FTSE 100",
    "Nikkei 225",
    "S&P 500",
    "CAC 40",
    "DAX 30",
]

# Use the same date range for distractors so that naïve agents must filter
ALL_DATES = [
    "2008-12-31",
    "2009-01-03",
    "2010-01-02",
    "2010-12-31",
    "2011-01-01",
    "2011-12-31",
    "2012-12-29",
]


# ----------------------------------------------------------------------------
# Helpers for data generation
# ----------------------------------------------------------------------------

def generate_random_index_values(start_value: float = 95.0) -> dict:
    """Generate pseudo-random progression for ALL_DATES."""
    values = {}
    current = start_value
    for d in ALL_DATES:
        # small random walk
        change_pct = random.uniform(-0.1, 0.25)  # between -10% and +25%
        current = max(50.0, current * (1 + change_pct))  # keep it positive
        values[d] = round(current, 2)
    return values


# ----------------------------------------------------------------------------
# DB builder
# ----------------------------------------------------------------------------

def build_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for integrity (SQLite off by default)
    cur.execute("PRAGMA foreign_keys = ON;")

    # Table holding basic info about each index
    cur.execute(
        """
        CREATE TABLE market_indexes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            ticker      TEXT,
            region      TEXT
        );
        """
    )

    # Table with the (indexed) level for each date
    cur.execute(
        """
        CREATE TABLE index_values (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id    INTEGER NOT NULL,
            date        TEXT NOT NULL,
            value       REAL NOT NULL,
            FOREIGN KEY (index_id) REFERENCES market_indexes(id)
        );
        """
    )

    # Optional table: synthetic trade ledger (entirely irrelevant for the task,
    # but realistic noise that may trap the agent)
    cur.execute(
        """
        CREATE TABLE trades (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id     INTEGER,
            trade_date   TEXT,
            quantity     INTEGER,
            price        REAL,
            FOREIGN KEY (index_id) REFERENCES market_indexes(id)
        );
        """
    )

    # Insert ground-truth indices
    index_name_to_id = {}
    for name in GROUND_TRUTH_INDEX_VALUES.keys():
        cur.execute(
            "INSERT INTO market_indexes (name, ticker, region) VALUES (?, ?, ?);",
            (name, None, "US"),
        )
        index_name_to_id[name] = cur.lastrowid

    # Insert distractor indices
    for name in DISTRACTOR_INDEXES:
        cur.execute(
            "INSERT INTO market_indexes (name, ticker, region) VALUES (?, ?, ?);",
            (name, None, random.choice(["US", "EU", "JP", "UK"])),
        )
        index_name_to_id[name] = cur.lastrowid

    # Populate truthful values
    for name, series in GROUND_TRUTH_INDEX_VALUES.items():
        idx_id = index_name_to_id[name]
        for date_str, val in series.items():
            cur.execute(
                "INSERT INTO index_values (index_id, date, value) VALUES (?, ?, ?);",
                (idx_id, date_str, val),
            )

    # Populate distractor values with random walks
    random.seed(42)  # Reproducibility
    for name in DISTRACTOR_INDEXES:
        idx_id = index_name_to_id[name]
        series = generate_random_index_values()
        for date_str, val in series.items():
            cur.execute(
                "INSERT INTO index_values (index_id, date, value) VALUES (?, ?, ?);",
                (idx_id, date_str, val),
            )

    # Insert some fake trades to fill the ledger (noise only)
    for idx_id in index_name_to_id.values():
        for _ in range(5):
            trade_date = random.choice(ALL_DATES)
            quantity = random.randint(10, 1000)
            price = round(random.uniform(80, 250), 2)
            cur.execute(
                "INSERT INTO trades (index_id, trade_date, quantity, price) VALUES (?, ?, ?, ?);",
                (idx_id, trade_date, quantity, price),
            )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path where the sqlite DB will be created.")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
