import argparse
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic DB Generator for the Aeronautics Backlog Scenario
--------------------------------------------------------------------
This *augmented* version of the database purposefully introduces a richer,
more distracting schema than the minimal version.  The correct information
needed to answer the original question – the Aeronautics segment backlog at
*year-end* (December) for 2013-2015 – is still present, but it is now buried
among:
  • Several business segments (Aeronautics, Space Systems, Rotary & Mission
    Systems) and extraneous years (2011-2017).
  • Monthly backlog entries for every segment (January-December), stored in a
    granular history table rather than one row per year.
  • Additional financial metrics tables that are *not* needed for the
    question.

Schema (relevant parts)
=======================
Table: segments
    segment_id  INTEGER PRIMARY KEY
    name        TEXT UNIQUE           -- e.g. "Aeronautics"

Table: backlog_history
    segment_id      INTEGER           -- FK → segments.segment_id
    year            INTEGER           -- Calendar year (e.g. 2014)
    month           INTEGER           -- 1-12 (January-December)
    backlog_million INTEGER           -- Backlog value in millions
    PRIMARY KEY (segment_id, year, month)

Table: financial_metrics   (irrelevant noise)
    metric_id   INTEGER PRIMARY KEY
    name        TEXT UNIQUE          -- e.g. "net_sales", "operating_profit"

Table: metric_values       (irrelevant noise)
    metric_id   INTEGER
    segment_id  INTEGER
    year        INTEGER
    value       INTEGER
    PRIMARY KEY (metric_id, segment_id, year)

Only the backlog_history table for the *Aeronautics* segment, *month = 12*,
years 2013-2015 contains the gold values:
    2013-12 → 28000
    2014-12 → 27600
    2015-12 → 31800

All other rows are synthetic noise generated with pseudo-random values.
"""

###############################################################################
# Helper functions
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or open) the SQLite database located at *db_path*."""
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Main entities
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS backlog_history (
            segment_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            month           INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
            backlog_million INTEGER NOT NULL,
            PRIMARY KEY (segment_id, year, month),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Extra distraction tables ----------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric_id INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            metric_id  INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      INTEGER NOT NULL,
            PRIMARY KEY (metric_id, segment_id, year),
            FOREIGN KEY (metric_id)  REFERENCES financial_metrics(metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )
    conn.commit()


def populate_segments(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert a standard set of business segments and return the rows."""
    segments = [
        (1, "Aeronautics"),
        (2, "Space Systems"),
        (3, "Rotary & Mission Systems"),
    ]
    cur.executemany("INSERT OR IGNORE INTO segments (segment_id, name) VALUES (?, ?);", segments)
    return segments


def populate_backlog_history(cur: sqlite3.Cursor, segments: List[Tuple[int, str]]):
    """Generate synthetic monthly backlog figures for every segment.

    Aeronautics December values for 2013-2015 are set to the ground-truth
    numbers; everything else is noisy data.
    """
    random.seed(42)  # deterministic

    # Ground-truth mapping: (year → backlog_million)
    aeronautics_truth = {
        2013: 28000,
        2014: 27600,
        2015: 31800,
    }

    years_range = range(2011, 2018)  # 2011-2017 inclusive (adds irrelevant years)

    rows_to_insert = []
    for segment_id, name in segments:
        for year in years_range:
            # Start each year with a random backlog base for noise
            base = random.randint(20000, 35000)
            growth = random.randint(-1500, 1500)
            for month in range(1, 13):
                if name == "Aeronautics" and year in aeronautics_truth and month == 12:
                    value = aeronautics_truth[year]
                else:
                    # Synthetic monthly trend: base +/- small random walk
                    value = base + int(growth * (month / 12)) + random.randint(-500, 500)
                rows_to_insert.append((segment_id, year, month, value))

    cur.executemany(
        """
        INSERT OR REPLACE INTO backlog_history
            (segment_id, year, month, backlog_million)
        VALUES (?, ?, ?, ?);
        """,
        rows_to_insert,
    )


def populate_noise_metrics(cur: sqlite3.Cursor, segments: List[Tuple[int, str]]):
    """Insert additional financial metrics that are irrelevant to the question."""
    metrics = [
        (1, "net_sales"),
        (2, "operating_profit"),
        (3, "contract_awards"),
    ]
    cur.executemany("INSERT OR IGNORE INTO financial_metrics (metric_id, name) VALUES (?, ?);", metrics)

    random.seed(1337)
    years_range = range(2011, 2018)
    rows = []
    for metric_id, _ in metrics:
        for segment_id, _ in segments:
            for year in years_range:
                value = random.randint(5000, 40000)
                rows.append((metric_id, segment_id, year, value))
    cur.executemany(
        """
        INSERT OR REPLACE INTO metric_values (metric_id, segment_id, year, value)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    segments = populate_segments(cur)
    populate_backlog_history(cur, segments)
    populate_noise_metrics(cur, segments)
    conn.commit()

###############################################################################
# Main entry point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Create an *augmented* synthetic finance DB for the backlog question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
