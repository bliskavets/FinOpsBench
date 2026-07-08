import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a **richer** SQLite database than the minimal one created in
step-2.  The new schema is intentionally more granular and contains additional
rows that are *not* required to answer the target question.  The objective is
purely to make the environment noisier so that an agent has to reason over a
larger search space while the golden answer (17.2 %) is still present and
reachable via a multi-hop path.

Schema
======
1. property_types
   -----------------------------------------------------------
   id      INTEGER PRIMARY KEY
   name    TEXT NOT NULL                -- e.g. "outpatient medical"
   region  TEXT NOT NULL                -- e.g. "US", "CA", "UK"
   UNIQUE(name, region)                 -- avoid exact duplicates

2. financials
   -----------------------------------------------------------
   id               INTEGER PRIMARY KEY
   property_type_id INTEGER NOT NULL    -- FK -> property_types(id)
   year             INTEGER NOT NULL    -- e.g. 2016, 2017, 2018 …
   metric           TEXT NOT NULL       -- "noi_usd_thousands", "pct_total_noi", "property_count"
   value            REAL NOT NULL       -- stored as REAL for arithmetic

   A composite index (property_type_id, year, metric) accelerates look-ups.

How the target value is stored
------------------------------
Row inserted into `financials`:
    property_type  = "outpatient medical"  (region = "US")
    year           = 2017
    metric         = "pct_total_noi"
    value          = 17.2

Additional distracting data include metrics for other years (2016 & 2018),
extra property types ("outpatient medical – Canada", "outpatient ancillary", …),
and a complete set of 2017 metrics for each property type so that the agent
cannot retrieve the answer by simply pulling the *first* matching row.
"""

################################################################################
# Helper functions                                                               #
################################################################################

def _conn(db_path: str) -> sqlite3.Connection:
    """Create a NEW connection, overwriting any pre-existing DB at the path."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    # Enforce foreign keys for referential integrity
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE property_types (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL,
            region  TEXT NOT NULL,
            UNIQUE(name, region)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financials (
            id               INTEGER PRIMARY KEY,
            property_type_id INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            metric           TEXT NOT NULL,
            value            REAL NOT NULL,
            FOREIGN KEY(property_type_id) REFERENCES property_types(id)
        );
        """
    )

    cur.execute(
        """
        CREATE INDEX idx_financials_lookup
              ON financials(property_type_id, year, metric);
        """
    )

    conn.commit()


################################################################################
# Data population                                                               #
################################################################################

def _insert_property_types(cur: sqlite3.Cursor) -> None:
    """Insert all property types we care about, plus some decoys."""
    property_types: List[Tuple[str, str]] = [
        ("triple-net", "US"),
        ("seniors housing operating", "US"),
        ("outpatient medical", "US"),              # <-- answer lives here
        ("outpatient medical", "CA"),              # decoy: same name different region
        ("outpatient ancillary", "US"),            # decoy: similar wording
        ("ambulatory surgery", "US"),
        ("totals", "GLOBAL"),                       # aggregated totals row
    ]
    cur.executemany(
        "INSERT INTO property_types(name, region) VALUES (?, ?);",
        property_types,
    )


def _insert_financials(cur: sqlite3.Cursor) -> None:
    """Populate the financials table with both relevant and irrelevant rows."""

    # Helper to get PK for a given (name, region)
    def pt_id(name: str, region: str) -> int:
        row = cur.execute(
            "SELECT id FROM property_types WHERE name=? AND region=?;",
            (name, region),
        ).fetchone()
        return row[0]

    rows: List[Tuple[int, int, str, float]] = []

    # 2017 data — authoritative for the question --------------------------------
    rows += [
        (pt_id("triple-net", "US"), 2017, "pct_total_noi", 43.3),
        (pt_id("seniors housing operating", "US"), 2017, "pct_total_noi", 39.5),
        (pt_id("outpatient medical", "US"), 2017, "pct_total_noi", 17.2),  # GOLD
        (pt_id("totals", "GLOBAL"), 2017, "pct_total_noi", 100.0),
    ]

    # Also add the NOI dollar values & property counts for completeness
    rows += [
        (pt_id("triple-net", "US"), 2017, "noi_usd_thousands", 967084),
        (pt_id("seniors housing operating", "US"), 2017, "noi_usd_thousands", 880026),
        (pt_id("outpatient medical", "US"), 2017, "noi_usd_thousands", 384068),
        (pt_id("totals", "GLOBAL"), 2017, "noi_usd_thousands", 2231178),
        (pt_id("triple-net", "US"), 2017, "property_count", 573),
        (pt_id("seniors housing operating", "US"), 2017, "property_count", 443),
        (pt_id("outpatient medical", "US"), 2017, "property_count", 270),
        (pt_id("totals", "GLOBAL"), 2017, "property_count", 1286),
    ]

    # 2016 and 2018 data — noise / distractors ----------------------------------
    import random
    for yr in (2016, 2018):
        for name, region in (
            ("triple-net", "US"),
            ("seniors housing operating", "US"),
            ("outpatient medical", "US"),
            ("outpatient medical", "CA"),
            ("outpatient ancillary", "US"),
        ):
            rows.append(
                (pt_id(name, region), yr, "pct_total_noi", round(random.uniform(5, 50), 1))
            )

    # Commit all rows
    cur.executemany(
        "INSERT INTO financials(property_type_id, year, metric, value) VALUES (?, ?, ?, ?);",
        rows,
    )

################################################################################
# Entry-point                                                                   #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be stored.",
    )
    args = parser.parse_args()

    with _conn(args.output) as conn:
        _create_schema(conn)
        cur = conn.cursor()
        _insert_property_types(cur)
        _insert_financials(cur)
        conn.commit()
        conn.execute("VACUUM;")  # Shrink DB size & finalize


if __name__ == "__main__":
    main()
