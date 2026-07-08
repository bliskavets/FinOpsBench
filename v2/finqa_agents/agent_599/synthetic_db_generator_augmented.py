"""synthetic_db_generator_augmented.py

This script builds a *richer* SQLite database than the minimal version used in
`synthetic_db_generator.py`.  The goal of the augmented DB is to introduce extra
schema layers, additional (distractor) segments and metrics, while still
keeping the ground-truth information needed to solve the task accessible – but
now buried a bit deeper.

Database file name (unless overridden by CLI): synthetic_finance.db

Schema -----------------------------------------------------------------------
1. Segments
   - segment_id            INTEGER PRIMARY KEY
   - segment_name          TEXT               -- e.g. "Glass"
   - is_discontinued       INTEGER            -- 1 = discontinued, 0 = active
   - discontinued_year     INTEGER NULLABLE   -- First year fully discontinued

2. FinancialYears (purely cosmetic meta table)
   - year                  INTEGER PRIMARY KEY
   - currency              TEXT (e.g. "USD")

3. SegmentNetSales
   - segment_id            INTEGER  (FK → Segments.segment_id)
   - year                  INTEGER  (FK → FinancialYears.year)
   - net_sales_millions    REAL
   - PRIMARY KEY (segment_id, year)

4. SegmentOperatingIncome
   - segment_id            INTEGER  (FK → Segments.segment_id)
   - year                  INTEGER
   - operating_income_millions REAL
   - PRIMARY KEY (segment_id, year)

5. SegmentAssets (IRRELEVANT for the task – distraction)
   - segment_id            INTEGER
   - year                  INTEGER
   - total_assets_millions REAL

Only "Glass" segment rows contain the authoritative figures that can lead to
answering the question.  Other segments and extra tables are injected to make
exploration harder for naive agents.
"""

import argparse
import os
import random
import sqlite3
from typing import List, Tuple

###############################################################################
# Helper utilities
###############################################################################

def _exec_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script inside a transaction."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


###############################################################################
# Data generators for distraction rows (pseudo-random but deterministic).
###############################################################################

RND = random.Random(2025)  # Deterministic seed so CI runs are reproducible.

def _generate_distractor_financials(years: List[int]) -> Tuple[List[Tuple[int, int, float]], List[Tuple[int, int, float]]]:
    """Produce semi-random net-sales and op-income rows for non-glass segments."""

    # Segment IDs for non-glass entries (match those inserted in _insert_segments)
    other_segment_ids = [2, 3, 4]

    net_sales_rows = []
    op_income_rows = []

    for seg_id in other_segment_ids:
        base_sales = RND.uniform(500, 5000)  # Starting point
        base_margin = RND.uniform(0.05, 0.20)  # Profitability ratio
        growth = RND.uniform(-0.05, 0.10)  # Year-over-year change

        for idx, yr in enumerate(years):
            # Simple geometric growth model
            sales = round(base_sales * ((1 + growth) ** idx), 1)
            op_income = round(sales * (base_margin + RND.uniform(-0.02, 0.02)), 1)
            net_sales_rows.append((seg_id, yr, sales))
            op_income_rows.append((seg_id, yr, op_income))

    return net_sales_rows, op_income_rows


###############################################################################
# Core build routine
###############################################################################

def build_augmented_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or "./", exist_ok=True)
    conn = sqlite3.connect(db_path)

    # ------------------------------------------------------------------
    # 1. Schema
    # ------------------------------------------------------------------
    _exec_script(
        conn,
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS SegmentAssets;
        DROP TABLE IF EXISTS SegmentOperatingIncome;
        DROP TABLE IF EXISTS SegmentNetSales;
        DROP TABLE IF EXISTS FinancialYears;
        DROP TABLE IF EXISTS Segments;

        CREATE TABLE Segments (
            segment_id        INTEGER PRIMARY KEY,
            segment_name      TEXT NOT NULL UNIQUE,
            is_discontinued   INTEGER NOT NULL CHECK(is_discontinued IN (0,1)),
            discontinued_year INTEGER
        );

        CREATE TABLE FinancialYears (
            year     INTEGER PRIMARY KEY,
            currency TEXT NOT NULL
        );

        CREATE TABLE SegmentNetSales (
            segment_id         INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            net_sales_millions REAL    NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES Segments(segment_id),
            FOREIGN KEY (year)       REFERENCES FinancialYears(year)
        );

        CREATE TABLE SegmentOperatingIncome (
            segment_id               INTEGER NOT NULL,
            year                     INTEGER NOT NULL,
            operating_income_millions REAL    NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES Segments(segment_id),
            FOREIGN KEY (year)       REFERENCES FinancialYears(year)
        );

        CREATE TABLE SegmentAssets (
            segment_id          INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            total_assets_millions REAL NOT NULL,
            PRIMARY KEY (segment_id, year)
        );
        """,
    )

    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 2. Static reference data
    # ------------------------------------------------------------------
    segments_rows = [
        (1, "Glass", 1, 2017),
        (2, "Performance Coatings", 0, None),
        (3, "Industrial Coatings", 0, None),
        (4, "Chemicals", 1, 2015),  # another discontinued segment
    ]
    cur.executemany(
        "INSERT INTO Segments (segment_id, segment_name, is_discontinued, discontinued_year) VALUES (?,?,?,?);",
        segments_rows,
    )

    years = [2016, 2017, 2018]
    cur.executemany(
        "INSERT INTO FinancialYears (year, currency) VALUES (?, 'USD');",
        [(yr,) for yr in years],
    )

    # ------------------------------------------------------------------
    # 3. Insert TRUTHFUL rows for the Glass segment (segment_id = 1)
    # ------------------------------------------------------------------
    glass_net_sales = [
        (1, 2016, 908.0),
        (1, 2017, 217.0),
        (1, 2018, 2014.0),
    ]
    glass_op_income = [
        (1, 2016, 111.0),
        (1, 2017, 30.0),
        (1, 2018, 21.0),
    ]

    cur.executemany(
        "INSERT INTO SegmentNetSales (segment_id, year, net_sales_millions) VALUES (?,?,?);",
        glass_net_sales,
    )
    cur.executemany(
        "INSERT INTO SegmentOperatingIncome (segment_id, year, operating_income_millions) VALUES (?,?,?);",
        glass_op_income,
    )

    # ------------------------------------------------------------------
    # 4. Add distraction data for other segments
    # ------------------------------------------------------------------
    extra_sales, extra_income = _generate_distractor_financials(years)
    cur.executemany(
        "INSERT INTO SegmentNetSales (segment_id, year, net_sales_millions) VALUES (?,?,?);",
        extra_sales,
    )
    cur.executemany(
        "INSERT INTO SegmentOperatingIncome (segment_id, year, operating_income_millions) VALUES (?,?,?);",
        extra_income,
    )

    # Also fill SegmentAssets with random fluff (not used in tools)
    asset_rows = [
        (seg_id, yr, round(RND.uniform(100, 1000), 1))
        for seg_id in [1, 2, 3, 4]
        for yr in years
    ]
    cur.executemany(
        "INSERT INTO SegmentAssets (segment_id, year, total_assets_millions) VALUES (?,?,?);",
        asset_rows,
    )

    conn.commit()
    conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the Glass-segment ROS task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
