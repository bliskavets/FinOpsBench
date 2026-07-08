import argparse
import sqlite3
import os
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* synthetic SQLite database that models the share‐
repurchase disclosure more granularly than the minimal version.  The schema is
split into multiple related tables so that retrieving the information required
for the question (average prices for October and December 2009) involves an
extra indirection step.

Schema overview
  periods
      id INTEGER PK
      period_text TEXT   e.g. "october 1-31 2009"
      month        INTEGER (1-12)
      year         INTEGER

  repurchase_stats
      id INTEGER PK
      period_id  INTEGER FK→periods(id)
      total_shares_purchased INTEGER
      average_price_paid     REAL  -- may be NULL when not reported

  budget_tracking   -- completely irrelevant to the target question (noise)
      id INTEGER PK
      period_id  INTEGER FK→periods(id)
      remaining_buyback_budget REAL

The augmentation adds irrelevant rows (different months/years) plus the budget
tracking table to increase the chance of distraction for an agentic model.
"""


# ---------------------------------------------------------------------------
# Data to be inserted
# ---------------------------------------------------------------------------
PERIOD_ROWS = [
    # id,               text,                     month, year
    (1, "october 1-31 2009",   10,   2009),
    (2, "november 1-30 2009",  11,   2009),
    (3, "december 1-31 2009",  12,   2009),
    # distraction rows
    (4, "january 1-31 2010",    1,   2010),
    (5, "september 1-30 2009",  9,   2009),
]

REPURCHASE_STATS_ROWS = [
    # (period_id, total_shares_purchased, average_price_paid)
    (1, 24980, 24.54),
    (2,    0,  None),   # no purchases; avg price not reported
    (3,   334, 32.03),
    (4,  1200, 40.12),   # noise – 2010
    (5, 10000, 23.00),   # noise – September 2009
]

BUDGET_TRACKING_ROWS = [
    # (period_id, remaining_buyback_budget)
    (1, 122_300_000.00),
    (2, 122_300_000.00),
    (3, 122_300_000.00),
    (4, 130_000_000.00),
    (5, 125_000_000.00),
]


# ---------------------------------------------------------------------------
# Helper / build logic
# ---------------------------------------------------------------------------

def _reset_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE periods (
            id           INTEGER PRIMARY KEY,
            period_text  TEXT UNIQUE NOT NULL,
            month        INTEGER NOT NULL,
            year         INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE repurchase_stats (
            id                          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id                   INTEGER NOT NULL,
            total_shares_purchased      INTEGER,
            average_price_paid          REAL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE budget_tracking (
            id                         INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id                  INTEGER NOT NULL,
            remaining_buyback_budget   REAL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )


def _populate(cur: sqlite3.Cursor):
    # periods
    cur.executemany(
        "INSERT INTO periods (id, period_text, month, year) VALUES (?, ?, ?, ?);",
        PERIOD_ROWS,
    )

    # repurchase_stats
    cur.executemany(
        """
        INSERT INTO repurchase_stats (period_id, total_shares_purchased, average_price_paid)
        VALUES (?, ?, ?);
        """,
        REPURCHASE_STATS_ROWS,
    )

    # budget_tracking (noise table)
    cur.executemany(
        "INSERT INTO budget_tracking (period_id, remaining_buyback_budget) VALUES (?, ?);",
        BUDGET_TRACKING_ROWS,
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def build_db(db_path: str):
    """Create the augmented synthetic finance DB at the provided path."""
    _reset_db(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate(cur)

    conn.commit()
    conn.close()


# If launched as a script ----------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
