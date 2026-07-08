import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Synthetic Database Generator – AUGMENTED VERSION
------------------------------------------------
This script builds a more elaborate SQLite database for the finance scenario.  
The schema is intentionally richer than what is strictly required so that an
LLM-agent must locate the correct information among distracting data.  

Schema
======
1. metric_definitions
   • metric_id   INTEGER PRIMARY KEY AUTOINCREMENT
   • metric_name TEXT UNIQUE NOT NULL            -- e.g. "Adjusted Effective Tax Rate"

2. yearly_metric_values
   • metric_id  INTEGER                          -- FK → metric_definitions.metric_id
   • year       INTEGER
   • value      REAL                             -- numeric value (e.g. 19.4)
   • unit       TEXT                             -- e.g. "percent", "USD-millions"
   • PRIMARY KEY (metric_id, year)

Only two rows are *critical* to answer the target question (Adjusted Effective
Tax Rate for 2018 and 2019); the rest are decoys to increase complexity.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE metric_definitions (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_metric_values (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value     REAL    NOT NULL,
            unit      TEXT    NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES metric_definitions(metric_id)
        );
        """
    )


def _insert_metric(cur: sqlite3.Cursor, name: str) -> int:
    """Insert a metric into metric_definitions (if not exists) and return its ID."""
    cur.execute("INSERT OR IGNORE INTO metric_definitions(metric_name) VALUES (?);", (name,))
    cur.execute("SELECT metric_id FROM metric_definitions WHERE metric_name = ?;", (name,))
    metric_id = cur.fetchone()[0]
    return metric_id


def _bulk_insert_yearly_values(
    cur: sqlite3.Cursor, metric_id: int, rows: List[Tuple[int, float, str]]
):
    """Insert many (year, value, unit) rows for the given metric_id."""
    cur.executemany(
        """
        INSERT OR REPLACE INTO yearly_metric_values(metric_id, year, value, unit)
        VALUES (?, ?, ?, ?);
        """,
        [(metric_id, yr, val, unit) for yr, val, unit in rows],
    )


def _generate_decoy_values(start: int, end: int, base: float, jitter: float) -> List[Tuple[int, float, str]]:
    """Return pseudo-random yearly values to serve as noise/decoys."""
    values = []
    current = base
    for year in range(start, end + 1):
        # Add small random walk
        current += random.uniform(-jitter, jitter)
        values.append((year, round(current, 1), "percent"))
    return values

# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. create schema
    _create_schema(cur)

    # 2. Insert metrics (one real, several distractors)
    metrics = [
        "Adjusted Effective Tax Rate",  # critical
        "Effective Tax Rate",           # distractor – similar wording
        "EBITDA Margin",
        "Net Income Margin",
        "Operating Cash Flow",
        "Capital Expenditure",
        "Adjusted EBITDA",
    ]

    metric_ids = {name: _insert_metric(cur, name) for name in metrics}

    # 3. Insert TRUE data for the key metric (only 2018 & 2019 needed)
    _bulk_insert_yearly_values(
        cur,
        metric_ids["Adjusted Effective Tax Rate"],
        [
            (2018, 18.6, "percent"),
            (2019, 19.4, "percent"),
        ],
    )

    # 4. Populate decoy metrics with multiple years (2016-2021) to clutter DB
    random.seed(42)  # reproducible noise

    # Decoy 1: "Effective Tax Rate" – similar but different numbers
    _bulk_insert_yearly_values(
        cur,
        metric_ids["Effective Tax Rate"],
        _generate_decoy_values(2016, 2021, base=25.0, jitter=1.0),
    )

    # Other unrelated metrics (percentages or USD-millions)
    _bulk_insert_yearly_values(
        cur,
        metric_ids["EBITDA Margin"],
        _generate_decoy_values(2016, 2021, base=35.0, jitter=0.5),
    )
    _bulk_insert_yearly_values(
        cur,
        metric_ids["Net Income Margin"],
        _generate_decoy_values(2016, 2021, base=18.0, jitter=0.7),
    )

    # Values in USD millions for cash flow-type metrics
    def usd_values(start_year: int, end_year: int, base: float, jitter: float):
        vals = []
        current = base
        for y in range(start_year, end_year + 1):
            current += random.uniform(-jitter, jitter) * 100
            vals.append((y, round(current, 1), "USD-millions"))
        return vals

    _bulk_insert_yearly_values(
        cur,
        metric_ids["Operating Cash Flow"],
        usd_values(2016, 2021, base=2500.0, jitter=2.5),
    )
    _bulk_insert_yearly_values(
        cur,
        metric_ids["Capital Expenditure"],
        usd_values(2016, 2021, base=800.0, jitter=1.2),
    )
    _bulk_insert_yearly_values(
        cur,
        metric_ids["Adjusted EBITDA"],
        usd_values(2016, 2021, base=3400.0, jitter=3.0),
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database")
    parser.add_argument(
        "--output", default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_augmented_db(args.output)
