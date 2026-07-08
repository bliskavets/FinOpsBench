import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
===================================
This *augmented* version of the synthetic-DB builder creates a richer and
more intricate schema than the minimal database produced by
``synthetic_db_generator.py``.  The goal is to force a multi-hop
reasoning path for an agent that tries to answer the question:

    "What was the percentage change in the asset-management revenue from
    2008 to 2009?"

Key ideas for extra complexity
------------------------------
1. **Hierarchical segments** – We add a *segments_catalog* table that
   supports parent/child hierarchies ("Asset Management" with regional
   sub-segments etc.).  The target number sits at the *parent* level,
   whereas additional rows at the child level act as distractors.
2. **Metric indirection** – Revenue figures live in *segment_revenue* and
   are referenced by *segment_id* rather than by name.
3. **Noise** – Additional, irrelevant years and business segments are
   inserted so that agents cannot rely on naïve "first row" heuristics.

Schema
------
segments_catalog
    segment_id          INTEGER  PRIMARY KEY
    segment_name        TEXT     UNIQUE NOT NULL
    parent_segment_id   INTEGER  NULL

segment_revenue
    year               INTEGER NOT NULL
    segment_id         INTEGER NOT NULL  -- FK to segments_catalog
    amount_mil         REAL    NOT NULL  -- USD millions
    PRIMARY KEY (year, segment_id)

We also create a *financial_statements* table filled with junk data that
serves purely as a decoy.
"""

DEFAULT_DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments_catalog (
            segment_id        INTEGER PRIMARY KEY,
            segment_name      TEXT UNIQUE NOT NULL,
            parent_segment_id INTEGER,
            FOREIGN KEY (parent_segment_id) REFERENCES segments_catalog(segment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_revenue (
            year        INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            amount_mil  REAL    NOT NULL,
            PRIMARY KEY (year, segment_id),
            FOREIGN KEY (segment_id) REFERENCES segments_catalog(segment_id)
        );
        """
    )

    # Optional, purely decorative table that *won't* be used by the
    # correct plan.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            year          INTEGER,
            statement_type TEXT,
            line_item      TEXT,
            amount         REAL
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------

SEGMENTS = [
    (1, "Corporate & Institutional Banking", None),
    (2, "Retail Banking", None),
    (3, "Asset Management", None),          # <-- *target* segment
    (4, "Asset Management – Europe", 3),    # children of Asset Management
    (5, "Asset Management – US", 3),
    (6, "Wealth Management", None),
]

# Core datapoints that the *correct* plan will read
CORE_REVENUE_ROWS = [
    # (year, segment_id, amount_mil)
    (2008, 3, 686.0),
    (2009, 3, 858.0),
]

# Distractor datapoints (random but reproducible)
random.seed(42)
DISTRACTOR_YEARS = [2006, 2007, 2010, 2011]
DISTRACTOR_SEGMENTS = [1, 2, 4, 5, 6]
DISTRACTOR_ROWS = []
for yr in DISTRACTOR_YEARS:
    for seg in DISTRACTOR_SEGMENTS:
        # generate amounts roughly in the same order of magnitude to be
        # plausible but irrelevant
        amt = round(random.uniform(400, 1500), 1)
        DISTRACTOR_ROWS.append((yr, seg, amt))

# Add distractors for 2008/2009 as well to make the DB noisier.
for seg in DISTRACTOR_SEGMENTS:
    for yr, base in [(2008, 600.0), (2009, 900.0)]:
        bump = random.uniform(-100, 100)
        DISTRACTOR_ROWS.append((yr, seg, round(base + bump, 1)))


def populate_segments(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO segments_catalog (segment_id, segment_name, parent_segment_id) VALUES (?, ?, ?);",
        SEGMENTS,
    )
    conn.commit()


def populate_revenue(conn: sqlite3.Connection) -> None:
    rows = CORE_REVENUE_ROWS + DISTRACTOR_ROWS
    conn.executemany(
        "INSERT OR REPLACE INTO segment_revenue (year, segment_id, amount_mil) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def populate_financial_statements(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    line_items = [
        "Net Interest Income",
        "Non-interest Income",
        "Provision for Credit Losses",
        "Operating Expenses",
    ]
    for yr in range(2006, 2012):
        for li in line_items:
            amt = round(random.uniform(1000, 20000), 1)
            cur.execute(
                "INSERT INTO financial_statements (year, statement_type, line_item, amount) VALUES (?, ?, ?, ?);",
                (yr, "Income Statement", li, amt),
            )
    conn.commit()


# ---------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Build DB afresh
    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_segments(conn)
        populate_revenue(conn)
        populate_financial_statements(conn)
        print(f"Augmented synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
