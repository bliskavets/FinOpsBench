"""Augmented synthetic database generator for the Performance-Coatings FX question.

Compared with the minimal version, the schema is deliberately more elaborate so
that an agent has to navigate a larger information space.  Nevertheless, the
information required to answer the target question (2008 Performance Coatings
sales excluding FX benefit) is still present and internally consistent.

Schema (overview)
-----------------
1. segments
   - segment_id     INTEGER PRIMARY KEY
   - segment_name   TEXT UNIQUE NOT NULL

2. annual_financials
   - segment_id     INTEGER REFERENCES segments(segment_id)
   - year           INTEGER
   - metric         TEXT      -- e.g.  'net_sales', 'segment_income'
   - amount_mil     REAL      -- values expressed in millions of USD
     PRIMARY KEY (segment_id, year, metric)

3. fx_effects
   - segment_id     INTEGER
   - year           INTEGER    -- the year whose reported figures include the FX impact
   - effect_basis   TEXT       -- describes what the percentage is applied to; we only
                                 store 'prev_year_sales' for the needed row but other
                                 values are inserted to add noise (e.g. 'constant_fx').
   - pct_effect     REAL       -- decimal fraction, e.g. 0.02 for +2 %
     PRIMARY KEY (segment_id, year, effect_basis)

4. quarterly_sales  (extraneous – added for complexity)
   - segment_id     INTEGER
   - year           INTEGER
   - quarter        INTEGER CHECK (quarter BETWEEN 1 AND 4)
   - amount_mil     REAL

5. regional_breakdown (extraneous)
   - segment_id     INTEGER
   - year           INTEGER
   - region         TEXT   -- 'North America', 'EMEA', etc.
   - net_sales_mil  REAL

Only a subset of these tables/rows will actually be accessed by the tools that
will be exposed to the agent.  The rest exists to make the DB appear richer and
create potential distraction paths.
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------


def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY,
            segment_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS annual_financials (
            segment_id   INTEGER,
            year         INTEGER,
            metric       TEXT,
            amount_mil   REAL,
            PRIMARY KEY (segment_id, year, metric),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS fx_effects (
            segment_id   INTEGER,
            year         INTEGER,
            effect_basis TEXT,
            pct_effect   REAL,
            PRIMARY KEY (segment_id, year, effect_basis),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS quarterly_sales (
            segment_id  INTEGER,
            year        INTEGER,
            quarter     INTEGER CHECK (quarter BETWEEN 1 AND 4),
            amount_mil  REAL,
            PRIMARY KEY (segment_id, year, quarter),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS regional_breakdown (
            segment_id    INTEGER,
            year          INTEGER,
            region        TEXT,
            net_sales_mil REAL,
            PRIMARY KEY (segment_id, year, region),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )


# ----------------------------------------------------------------------------
# Data insertion helpers
# ----------------------------------------------------------------------------

def _insert_segments(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert a fixed list of segment names and return [(id, name), ...]."""
    segment_names = [
        "Performance Coatings",
        "Industrial Coatings",
        "Architectural Coatings – EMEA",
        "Optical & Specialty Materials",
        "Commodity Chemicals",
        "Glass",
    ]
    cur.executemany("INSERT OR IGNORE INTO segments(segment_name) VALUES (?);", [ (n,) for n in segment_names ])
    cur.execute("SELECT segment_id, segment_name FROM segments;")
    return cur.fetchall()  # list of tuples


def _insert_annual_financials(cur: sqlite3.Cursor, seg_map: dict[str, int]) -> None:
    """Populate the annual_financials table with both relevant and irrelevant rows."""
    rows = [
        # Relevant sales figures
        (seg_map["Performance Coatings"], 2007, "net_sales", 3811),
        (seg_map["Performance Coatings"], 2008, "net_sales", 4716),
        # A couple more years to create noise
        (seg_map["Performance Coatings"], 2009, "net_sales", 3980),

        # Other segments (numbers taken from narrative/table where convenient or random)
        (seg_map["Industrial Coatings"], 2007, "net_sales", 3646),
        (seg_map["Industrial Coatings"], 2008, "net_sales", 3999),
        (seg_map["Architectural Coatings – EMEA"], 2008, "net_sales", 2249),
        (seg_map["Optical & Specialty Materials"], 2007, "net_sales", 1029),
        (seg_map["Optical & Specialty Materials"], 2008, "net_sales", 1134),
        (seg_map["Commodity Chemicals"], 2008, "net_sales", 1837),
        (seg_map["Glass"], 2008, "net_sales", 1914),
        # Segment income lines to add more metrics noise
        (seg_map["Performance Coatings"], 2008, "segment_income", 582),
        (seg_map["Industrial Coatings"], 2008, "segment_income", 212),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO annual_financials VALUES (?,?,?,?);",
        rows,
    )


def _insert_fx_effects(cur: sqlite3.Cursor, seg_map: dict[str, int]) -> None:
    rows = [
        # Critical row – FX uplift for 2008 reported Performance Coatings sales
        (seg_map["Performance Coatings"], 2008, "prev_year_sales", 0.02),
        # Decoy: a constant-currency disclosure not relevant for the task
        (seg_map["Performance Coatings"], 2008, "constant_fx", 0.00),
        # Other segments' FX rows to increase noise
        (seg_map["Industrial Coatings"], 2008, "prev_year_sales", 0.03),
    ]
    cur.executemany("INSERT OR REPLACE INTO fx_effects VALUES (?,?,?,?);", rows)


def _insert_quarterly_sales(cur: sqlite3.Cursor, seg_map: dict[str, int]) -> None:
    random.seed(42)
    for seg in seg_map.values():
        for year in (2007, 2008):
            base = random.uniform(700, 950)
            for q in range(1, 5):
                # just some random-ish numbers, irrelevant to main task
                amount = base + random.uniform(-50, 50)
                cur.execute(
                    "INSERT OR REPLACE INTO quarterly_sales VALUES (?,?,?,?);",
                    (seg, year, q, round(amount, 1)),
                )


def _insert_regional_breakdown(cur: sqlite3.Cursor, seg_map: dict[str, int]) -> None:
    regions = ["North America", "EMEA", "Asia-Pacific", "Latin America"]
    random.seed(7)
    for seg in seg_map.values():
        for year in (2007, 2008):
            remaining = random.uniform(500, 2000)
            for idx, region in enumerate(regions):
                if idx == len(regions) - 1:
                    amount = round(remaining, 1)
                else:
                    amount = round(random.uniform(0.1, 0.4) * remaining, 1)
                    remaining -= amount
                cur.execute(
                    "INSERT OR REPLACE INTO regional_breakdown VALUES (?,?,?,?);",
                    (seg, year, region, amount),
                )


# ----------------------------------------------------------------------------
# Main entry point
# ----------------------------------------------------------------------------

def create_augmented_db(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)

        # Build segment map {name: id}
        seg_tuples = _insert_segments(cur)
        seg_map = {name: sid for sid, name in seg_tuples}

        # Populate data tables
        _insert_annual_financials(cur, seg_map)
        _insert_fx_effects(cur, seg_map)
        _insert_quarterly_sales(cur, seg_map)
        _insert_regional_breakdown(cur, seg_map)

        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
