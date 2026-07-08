import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
-------------------------------------
This script creates a more complex version of the SQLite database that models
Lockheed Martin’s business segments and their yearly financial metrics.  It is
purposefully more elaborate than the minimal database generated in the initial
baseline so that an agent has to perform several hops (discover the correct
segment, locate the right metric, filter out irrelevant entries, and handle
unit conversions) before it can arrive at the answer.

Schema
======
1. segments
   + id           INTEGER PRIMARY KEY
   + name         TEXT UNIQUE – e.g. "MFC", "IS&GS", ...
   + description  TEXT

2. metric_definitions
   + id           INTEGER PRIMARY KEY
   + name         TEXT UNIQUE – e.g. "net_sales", "backlog_year_end", ...
   + description  TEXT

3. financial_metrics
   + segment_id   INTEGER  – FK → segments(id)
   + year         INTEGER
   + metric_id    INTEGER  – FK → metric_definitions(id)
   + value        INTEGER  – value expressed in *unit*
   + unit         TEXT     – one of "USD_MILLIONS", "USD_THOUSANDS"
   PRIMARY KEY (segment_id, year, metric_id)

Only three rows (MFC backlog_year_end for 2011-2013) are strictly required to
answer the target question, but we add plenty of distractor rows to increase
the search space:
  • additional business segments (Aeronautics, Rotary & Mission Systems, …)
  • multiple metrics per segment/year (net_sales, operating_profit, etc.)
  • quarterly backlog figures (backlog_q1 … backlog_q4)
  • a mix of units (thousands vs. millions)

The correct backlog_year_end values for MFC are:
  2011 → 14 400 (USD millions)
  2012 → 14 700 (USD millions)
  2013 → 15 000 (USD millions)
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_directory(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _create_schema(cursor: sqlite3.Cursor):
    # Drop existing artefacts to allow regeneration
    cursor.execute("DROP TABLE IF EXISTS financial_metrics;")
    cursor.execute("DROP TABLE IF EXISTS metric_definitions;")
    cursor.execute("DROP TABLE IF EXISTS segments;")

    # Create tables
    cursor.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE metric_definitions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE financial_metrics (
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value INTEGER NOT NULL,
            unit TEXT NOT NULL,
            PRIMARY KEY (segment_id, year, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id)  REFERENCES metric_definitions(id)
        );
        """
    )


def _insert_segments(cursor: sqlite3.Cursor) -> dict:
    """Insert business-segment rows and return a mapping name → id."""
    segments: List[Tuple[str, str]] = [
        ("MFC", "Missiles and Fire Control"),
        ("AERO", "Aeronautics"),
        ("RMS", "Rotary and Mission Systems"),
        ("ISGS", "Information Systems & Global Solutions"),
    ]
    cursor.executemany("INSERT INTO segments (name, description) VALUES (?, ?);", segments)
    cursor.execute("SELECT id, name FROM segments;")
    return {name: sid for sid, name in cursor.fetchall()}


def _insert_metric_definitions(cursor: sqlite3.Cursor) -> dict:
    """Insert metric definition rows and return a mapping name → id."""
    metric_names = [
        ("net_sales", "Net sales for the fiscal year (USD millions)"),
        ("operating_profit", "Operating profit (USD millions)"),
        ("operating_margin", "Operating margin (percentage * 10)"),
        ("backlog_year_end", "Backlog at fiscal year end (USD millions)"),
        # Quarter backlog metrics as distractions
        ("backlog_q1", "Backlog at end of Q1 (USD millions)"),
        ("backlog_q2", "Backlog at end of Q2 (USD millions)"),
        ("backlog_q3", "Backlog at end of Q3 (USD millions)"),
        ("backlog_q4", "Backlog at end of Q4 (USD millions)"),
    ]
    cursor.executemany("INSERT INTO metric_definitions (name, description) VALUES (?, ?);", metric_names)
    cursor.execute("SELECT id, name FROM metric_definitions;")
    return {name: mid for mid, name in cursor.fetchall()}


def _random_value(low: int, high: int) -> int:
    """Return a random integer between *low* and *high* inclusive."""
    return random.randint(low, high)


def _populate_distractor_data(cursor: sqlite3.Cursor, seg_ids: dict, met_ids: dict):
    """Insert lots of irrelevant rows to make the DB noisy."""
    years = [2011, 2012, 2013, 2014, 2015]
    for seg_name, seg_id in seg_ids.items():
        if seg_name == "MFC":
            continue  # We will insert the real MFC data later
        for yr in years:
            # net sales, operating profit, etc. use USD_MILLIONS
            cursor.execute(
                "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
                (seg_id, yr, met_ids["net_sales"], _random_value(5000, 12000), "USD_MILLIONS"),
            )
            cursor.execute(
                "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
                (seg_id, yr, met_ids["operating_profit"], _random_value(400, 2000), "USD_MILLIONS"),
            )
            cursor.execute(
                "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
                (seg_id, yr, met_ids["operating_margin"], _random_value(80, 250), "BPS"),
            )
            # Quarterly backlog figures in thousands to mislead
            for q in ("backlog_q1", "backlog_q2", "backlog_q3", "backlog_q4"):
                cursor.execute(
                    "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
                    (
                        seg_id,
                        yr,
                        met_ids[q],
                        _random_value(1_000_000, 3_000_000),  # thousands
                        "USD_THOUSANDS",
                    ),
                )


def _insert_true_mfc_backlog(cursor: sqlite3.Cursor, seg_id: int, met_id: int):
    """Insert the true backlog_year_end figures for MFC (in USD millions)."""
    backlog_data = [
        (2011, 14400),
        (2012, 14700),
        (2013, 15000),
    ]
    for yr, val in backlog_data:
        cursor.execute(
            "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
            (seg_id, yr, met_id, val, "USD_MILLIONS"),
        )

    # Also sprinkle in quarterly backlog rows with random thousands to distract
    for yr in (2011, 2012, 2013):
        for q in ("backlog_q1", "backlog_q2", "backlog_q3", "backlog_q4"):
            cursor.execute(
                "INSERT INTO financial_metrics VALUES (?, ?, ?, ?, ?);",
                (
                    seg_id,
                    yr,
                    met_ids[q],
                    _random_value(1_400_000, 1_600_000),  # thousands
                    "USD_THOUSANDS",
                ),
            )

# ---------------------------------------------------------------------------
# Main function
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    _ensure_directory(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)

    # Fill lookup tables
    seg_ids = _insert_segments(cur)
    global met_ids  # need inside _insert_true_mfc_backlog
    met_ids = _insert_metric_definitions(cur)

    # Populate noisy data for non-MFC segments
    _populate_distractor_data(cur, seg_ids, met_ids)

    # Insert the ground-truth backlog figures for MFC
    _insert_true_mfc_backlog(cur, seg_ids["MFC"], met_ids["backlog_year_end"])

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB for the MFC scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()