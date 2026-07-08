import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds an *augmented* version of the synthetic finance SQLite
repository produced in the basic environment.  The goal is to introduce a more
realistic (and therefore more challenging) schema that still allows the target
question to be answered, but forces an agent to reason over several tables and
potentially misleading extra data.

Key design choices made to increase complexity while preserving answerability:

1. Segmentation hierarchy – `segments` table contains parent/child relationships,
   so the agent may need to traverse or aggregate.  The high-level segments
   (e.g. "Merchant Services") have numerous children that roll up into them.

2. Granular financial rows – a single fiscal result is no longer stored in one
   place; instead the `financials` table records *one row per (year, segment)*.
   Both leaf-level and roll-up rows are present.  For the question at hand the
   correct merchant-services total is stored as a **roll-up** row for segment
   id 1, but distractor child rows are also present.

3. Irrelevant noise – additional geographies, years, and product lines are
   seeded so the agent cannot rely on simple heuristics such as "smallest
   database query".

The database file is written to the path supplied via `--output` (default
`synthetic_finance.db`).
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script."""
    cur.executescript(script)


def _insert_segments(cur: sqlite3.Cursor):
    """Populate the segments hierarchy."""
    segments: List[Tuple[int, str, int]] = [
        # id, name, parent_id (NULL => None)
        (1, "Merchant Services", None),
            (2, "Domestic Direct",                   1),
            (3, "Canada",                            1),
            (4, "Asia-Pacific",                      1),
            (5, "Central & Eastern Europe",          1),
            (6, "Domestic Indirect & Other",         1),
        (7, "Money Transfer",     None),
            (8, "Domestic Money Transfer",           7),
            (9, "Europe Money Transfer",             7),
        # A couple of red-herring product lines
        (11, "Corporate Solutions", None),
        (12, "Pre-Paid Cards",      None),
        (10, "Total Revenues",      None),  # treated like a segment for convenience
    ]

    cur.executemany(
        """
        INSERT INTO segments (segment_id, name, parent_id) VALUES (?, ?, ?)
        """,
        segments,
    )


def _insert_financial_rows(cur: sqlite3.Cursor):
    """Seed the financial facts (amounts are stored in *thousands* of USD)."""
    rows: List[Tuple[int, int, int]] = []  # year, segment_id, amount_thousands

    # ------------------------------------------------------------------
    # YEAR 2007 (distractor but realistic)
    # ------------------------------------------------------------------
    rows.extend([
        (2007, 2, 558_026),   # Domestic Direct
        (2007, 3, 224_570),   # Canada
        (2007, 4,  48_449),   # Asia-Pacific
        (2007, 5,  51_224),   # CEE
        (2007, 6,  46_873),   # Domestic Indirect & Other
        (2007, 1, 929_142),   # Merchant Services (ROLL-UP)
        (2007, 8, 115_416),   # Domestic Money Transfer
        (2007, 9,  16_965),   # Europe Money Transfer
        (2007, 7, 132_381),   # Money Transfer (ROLL-UP)
        (2007,10,1_061_523),  # Total Revenues
        # Noise product lines
        (2007,11, 42_000),    # Corporate Solutions
        (2007,12, 17_500),    # Pre-Paid Cards
    ])

    # ------------------------------------------------------------------
    # YEAR 2006 (the target year)
    # ------------------------------------------------------------------
    rows.extend([
        (2006, 2, 481_273),
        (2006, 3, 208_126),
        (2006, 4,   2_014),
        (2006, 5,  47_114),
        (2006, 6,  51_987),
        (2006, 1, 788_500),   # Merchant Services roll-up (correct numerator)
        (2006, 8, 109_067),
        (2006, 9,  10_489),
        (2006, 7, 119_556),   # Money Transfer roll-up
        (2006,10, 908_056),   # Total Revenues (correct denominator)
        # Noise
        (2006,11, 38_250),
        (2006,12, 15_300),
    ])

    # ------------------------------------------------------------------
    # YEAR 2005 (more distractor data)
    # ------------------------------------------------------------------
    rows.extend([
        (2005, 2, 410_047),
        (2005, 3, 175_190),
        (2005, 4,   2_014),
        (2005, 5,  40_598),
        (2005, 6,  62_033),
        (2005, 1, 687_868),
        (2005, 8,  91_448),
        (2005, 9,   5_015),
        (2005, 7,  96_463),
        (2005,10, 784_331),
        # Noise
        (2005,11, 30_125),
        (2005,12, 12_990),
    ])

    # Finally, add a couple of *very* old years to clutter search space
    rows.extend([
        (2004, 1, 620_000),
        (2004,10, 700_000),
    ])

    cur.executemany(
        """
        INSERT INTO financials (fiscal_year, segment_id, amount_thousands)
        VALUES (?, ?, ?)
        """,
        rows,
    )

# ---------------------------------------------------------------------------
# Main generator logic
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create schema from scratch each time
    _exec_script(cur, """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            segment_id  INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            parent_id   INTEGER,
            FOREIGN KEY(parent_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE financials (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            segment_id      INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id)
        );
    """)

    _insert_segments(cur)
    _insert_financial_rows(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created / overwritten",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()