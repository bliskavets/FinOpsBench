import argparse
import sqlite3
import os
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Creates an *augmented* SQLite database that mirrors a richer corporate
financial reporting environment.  Besides the minimal data required to solve
our target task, it adds extra segments, complete consolidated figures and
quarterly break-downs meant to increase the reasoning depth (and potential
pitfalls) for an autonomous agent.

Schema (v2 — augmented):

1. segments
   - segment_id      INTEGER PRIMARY KEY
   - name            TEXT UNIQUE NOT NULL

2. segment_financials
   - segment_id      INTEGER  (FK → segments.segment_id)
   - year            INTEGER
   - net_sales_millions  REAL
   PRIMARY KEY (segment_id, year)

3. segment_share
   - segment_id      INTEGER  (FK)
   - year            INTEGER
   - share_fraction  REAL      -- fraction of consolidated net sales
   PRIMARY KEY (segment_id, year)

4. consolidated_financials
   - year            INTEGER PRIMARY KEY
   - net_sales_millions  REAL  -- company-wide consolidated net sales

5. quarterly_consolidated
   - year            INTEGER
   - quarter         TEXT      -- 'Q1', 'Q2', 'Q3', 'Q4'
   - net_sales_millions REAL
   PRIMARY KEY (year, quarter)

Only the *Enterprise Mobility Solutions* (EMS) segment’s data is relevant to
the gold answer, but two distracting segments (Mobile Devices & Network
Infrastructure) plus redundant consolidated data are included for additional
complexity.
"""

SEGMENTS: List[Tuple[int, str]] = [
    (1, "Enterprise Mobility Solutions"),
    (2, "Mobile Devices"),
    (3, "Network Infrastructure"),
]

# ---------------------------------------------------------------------------
#  Hard-coded financial data
# ---------------------------------------------------------------------------
EMS_SALES = {2007: 7729.0, 2008: 8093.0, 2009: 7008.0}
EMS_SHARE = {2007: 0.21, 2008: 0.27, 2009: 0.32}

# Define arbitrary but plausible shares for the two other segments such that
# shares per year sum to 1.0 exactly (for data consistency)
MOBILE_SHARE = {2007: 0.49, 2008: 0.40, 2009: 0.23}
NETWORK_SHARE = {2007: 0.30, 2008: 0.33, 2009: 0.45}

# Helper to derive segment sales from share & total consolidated amount.  We
# will first compute the consolidated total for each year from the EMS data.

def compute_consolidated_totals() -> Dict[int, float]:
    return {
        year: round(EMS_SALES[year] / EMS_SHARE[year], 1) for year in EMS_SALES
    }

CONSOLIDATED_TOTALS = compute_consolidated_totals()

# Now derive sales for the other two segments so that the math lines up.
MOBILE_SALES = {
    yr: round(CONSOLIDATED_TOTALS[yr] * MOBILE_SHARE[yr], 1) for yr in EMS_SALES
}
NETWORK_SALES = {
    yr: round(CONSOLIDATED_TOTALS[yr] * NETWORK_SHARE[yr], 1) for yr in EMS_SALES
}

SEGMENT_SALES_DATA: Dict[int, Dict[int, float]] = {
    1: EMS_SALES,
    2: MOBILE_SALES,
    3: NETWORK_SALES,
}

SEGMENT_SHARE_DATA: Dict[int, Dict[int, float]] = {
    1: EMS_SHARE,
    2: MOBILE_SHARE,
    3: NETWORK_SHARE,
}

# ---------------------------------------------------------------------------
#  SQL helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS quarterly_consolidated;
        DROP TABLE IF EXISTS consolidated_financials;
        DROP TABLE IF EXISTS segment_share;
        DROP TABLE IF EXISTS segment_financials;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE segment_financials (
            segment_id         INTEGER,
            year               INTEGER,
            net_sales_millions REAL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE segment_share (
            segment_id     INTEGER,
            year           INTEGER,
            share_fraction REAL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE consolidated_financials (
            year               INTEGER PRIMARY KEY,
            net_sales_millions REAL
        );

        CREATE TABLE quarterly_consolidated (
            year               INTEGER,
            quarter            TEXT,
            net_sales_millions REAL,
            PRIMARY KEY (year, quarter),
            FOREIGN KEY (year) REFERENCES consolidated_financials(year)
        );
        """
    )
    conn.commit()


def populate_segments(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO segments (segment_id, name) VALUES (?, ?);", SEGMENTS
    )
    conn.commit()


def populate_segment_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert sales
    for seg_id, yearly in SEGMENT_SALES_DATA.items():
        records = [(seg_id, yr, val) for yr, val in yearly.items()]
        cur.executemany(
            "INSERT INTO segment_financials (segment_id, year, net_sales_millions) VALUES (?, ?, ?);",
            records,
        )
    # Insert share fractions
    for seg_id, yearly in SEGMENT_SHARE_DATA.items():
        records = [(seg_id, yr, val) for yr, val in yearly.items()]
        cur.executemany(
            "INSERT INTO segment_share (segment_id, year, share_fraction) VALUES (?, ?, ?);",
            records,
        )
    conn.commit()


def populate_consolidated(conn: sqlite3.Connection):
    cur = conn.cursor()
    records = [(yr, val) for yr, val in CONSOLIDATED_TOTALS.items()]
    cur.executemany(
        "INSERT INTO consolidated_financials (year, net_sales_millions) VALUES (?, ?);",
        records,
    )

    # Break each yearly total into 4 equal quarters (a red-herring dataset)
    quarter_labels = ["Q1", "Q2", "Q3", "Q4"]
    quarterly_records: List[Tuple[int, str, float]] = []
    for yr, total in CONSOLIDATED_TOTALS.items():
        q_val = round(total / 4.0, 2)
        quarterly_records.extend([(yr, q, q_val) for q in quarter_labels])

    cur.executemany(
        "INSERT INTO quarterly_consolidated (year, quarter, net_sales_millions) VALUES (?, ?, ?);",
        quarterly_records,
    )
    conn.commit()


# ---------------------------------------------------------------------------
#  Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database file to create",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_segments(conn)
        populate_segment_data(conn)
        populate_consolidated(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
