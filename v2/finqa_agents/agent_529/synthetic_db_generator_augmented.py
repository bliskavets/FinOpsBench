import argparse
import sqlite3
from pathlib import Path
from datetime import datetime
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* (and slightly more confusing) SQLite database than the
minimal version.  The data are split over several normalized tables and
augmented with additional series, extra calendar dates, and irrelevant noise
to make the reasoning path longer and more error-prone for an agent that
is not following a robust plan.

Schema (high-level)
-------------------
1. calendar_dates (date_id, date_text, year, month, day)
2. financial_series (series_id, name, category)
3. series_values  (value_id, series_id, date_id, value)

Only a subset of the rows are actually needed to obtain the answer to the
benchmark question (ratio of growth for Citi vs. S&P 500 between 2010 and
2013).  The rest are distractors.
"""

# ---------------------------------------------------------------------------
# Core data required for the task
# ---------------------------------------------------------------------------
CORE_DATES = [
    "31-dec-2010",
    "30-dec-2011",
    "31-dec-2012",
    "31-dec-2013",
    "31-dec-2014",
    "31-dec-2015",
]

CITI_VALUES = [100.00, 55.67, 83.81, 110.49, 114.83, 110.14]
SP500_VALUES = [100.00, 102.11, 118.45, 156.82, 178.28, 180.75]
SP_FIN_VALUES = [100.00, 82.94, 106.84, 144.90, 166.93, 164.39]

# ---------------------------------------------------------------------------
# Additional noisy data to mislead poorly planned agents
# ---------------------------------------------------------------------------
EXTRA_DATES = [
    "30-jun-2010",
    "30-sep-2010",
    "30-jun-2013",
    "30-sep-2013",
    "29-dec-2013",  # close, but *not* the final trading day
    "15-jun-2011",
    "15-jan-2012",
]

EXTRA_SERIES = [
    ("AAPL_TOTAL_RETURN", "equity"),
    ("RUSSELL2000_TOTAL_RETURN", "index"),
    ("DXY_DOLLAR_INDEX", "macro"),
]

# ---------------------------------------------------------------------------
# SQL helpers
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS calendar_dates (
    date_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    date_text   TEXT UNIQUE NOT NULL,
    year        INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    day         INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS financial_series (
    series_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL,
    category    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS series_values (
    value_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    series_id   INTEGER NOT NULL,
    date_id     INTEGER NOT NULL,
    value       REAL    NOT NULL,
    FOREIGN KEY(series_id) REFERENCES financial_series(series_id),
    FOREIGN KEY(date_id)   REFERENCES calendar_dates(date_id)
);
"""

# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def _upsert_date(cur: sqlite3.Cursor, date_str: str) -> int:
    """Insert the date into calendar_dates if it doesn't exist, return date_id."""
    dt = datetime.strptime(date_str, "%d-%b-%Y")
    cur.execute(
        "INSERT OR IGNORE INTO calendar_dates (date_text, year, month, day) VALUES (?,?,?,?)",
        (date_str, dt.year, dt.month, dt.day),
    )
    cur.execute("SELECT date_id FROM calendar_dates WHERE date_text = ?", (date_str,))
    return cur.fetchone()[0]


def _upsert_series(cur: sqlite3.Cursor, name: str, category: str) -> int:
    """Insert the series if absent, return series_id."""
    cur.execute(
        "INSERT OR IGNORE INTO financial_series (name, category) VALUES (?,?)",
        (name, category),
    )
    cur.execute("SELECT series_id FROM financial_series WHERE name = ?", (name,))
    return cur.fetchone()[0]

# ---------------------------------------------------------------------------
# Main builder function
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    if Path(db_path).exists():
        Path(db_path).unlink()  # always start fresh to keep things deterministic

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Create schema
    cur.executescript(SCHEMA_SQL)

    # 2) Insert all calendar dates (core + extras)
    all_dates = CORE_DATES + EXTRA_DATES
    for date_str in all_dates:
        _upsert_date(cur, date_str)

    # 3) Insert financial series (core + extras)
    core_series_info = [
        ("CITI_TOTAL_RETURN", "equity"),
        ("SP500_TOTAL_RETURN", "index"),
        ("SP_FINANCIALS_TOTAL_RETURN", "index"),
    ]

    for name, cat in core_series_info + EXTRA_SERIES:
        _upsert_series(cur, name, cat)

    # 4) Populate *core* series values (those needed for the answer)
    def _insert_series_values(series_name: str, values: list[float]):
        series_id = _upsert_series(cur, series_name, "equity")
        for date_str, val in zip(CORE_DATES, values):
            date_id = _upsert_date(cur, date_str)
            cur.execute(
                "INSERT INTO series_values (series_id, date_id, value) VALUES (?,?,?)",
                (series_id, date_id, val),
            )

    _insert_series_values("CITI_TOTAL_RETURN", CITI_VALUES)
    _insert_series_values("SP500_TOTAL_RETURN", SP500_VALUES)
    _insert_series_values("SP_FINANCIALS_TOTAL_RETURN", SP_FIN_VALUES)

    # 5) Populate *extra* noisy values with random data
    random.seed(42)
    for name, _cat in EXTRA_SERIES:
        series_id = _upsert_series(cur, name, _cat)
        for date_str in all_dates:
            date_id = _upsert_date(cur, date_str)
            # 50% chance to insert a random value for distraction
            if random.random() < 0.5:
                fake_val = round(random.uniform(50.0, 250.0), 2)
                cur.execute(
                    "INSERT OR IGNORE INTO series_values (series_id, date_id, value) VALUES (?,?,?)",
                    (series_id, date_id, fake_val),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
