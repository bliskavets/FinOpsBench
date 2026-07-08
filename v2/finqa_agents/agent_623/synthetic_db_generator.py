import argparse
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# synthetic_db_generator.py
# ---------------------------------------------------------------------------
# This script generates a very small SQLite database that is just sufficient
# to answer the question:
#     "What was the average total property & casualty investment earnings
#      net realized capital gains from 2002 to 2004?"
#
# In the base-level environment we only include the minimum amount of data
# needed to compute the answer (no distractions yet – those will be added in
# the augmented version).
# ---------------------------------------------------------------------------

DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS investment_metrics (
    metric_name TEXT NOT NULL,
    year        INTEGER NOT NULL,
    value       REAL NOT NULL,
    PRIMARY KEY (metric_name, year)
);
"""

# The data we need: net realized capital gains (after-tax) for 2002-2004.
# Values are taken directly from the scenario table.
DATA: List[Tuple[str, int, float]] = [
    ("net_realized_capital_gains_after_tax", 2002, -44.0),
    ("net_realized_capital_gains_after_tax", 2003, 165.0),
    ("net_realized_capital_gains_after_tax", 2004, 87.0),
]

def populate_db(conn: sqlite3.Connection) -> None:
    """Insert the predefined rows into the database."""
    with conn:
        conn.executescript(DB_SCHEMA)
        conn.executemany(
            "INSERT OR REPLACE INTO investment_metrics (metric_name, year, value) VALUES (?, ?, ?);",
            DATA,
        )


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        populate_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
