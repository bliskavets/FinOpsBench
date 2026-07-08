import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
An augmented synthetic‐database generator for the capital-metrics scenario
-----------------------------------------------------------------------
The goal of this generator is to create a *richer* SQLite schema than the
minimal one that is strictly required to answer the question.  The added
complexity is intended to make tool-use planning harder for autonomous
agents while **keeping the true answer reachable** (now through several
"hops").

Schema overview
===============
1. categories
   • id          INTEGER PRIMARY KEY
   • name        TEXT UNIQUE        – human-readable grouping label.

2. metrics
   • id          INTEGER PRIMARY KEY
   • name        TEXT UNIQUE        – canonical / verbose description.
   • category_id INTEGER            – FK → categories(id)

3. metric_aliases
   • metric_id   INTEGER            – FK → metrics(id)
   • alias       TEXT               – alternative spellings / shorthands.
   (PRIMARY KEY (metric_id, alias))

4. metric_values
   • metric_id   INTEGER            – FK → metrics(id)
   • year        INTEGER
   • value       INTEGER            – value stored *in millions USD*.
   (PRIMARY KEY (metric_id, year))

Besides inserting the two core metrics required to answer the question we
populate the DB with *distractor* metrics, aliases and yearly values to
complicate the search space.
"""

# ---------------------------------------------------------------------------
# Helper data for population
# ---------------------------------------------------------------------------

# Core metrics and their true 2013 values (needed for the answer)
CORE_METRICS = [
    (
        "Basel I Tier 1 Common Capital",  # canonical name
        "capital",                        # category
        [
            "basel i tier1 common capital",  # aliases (lower-case, no punctuation)
            "basel i t1 common cap",         # short alias
        ],
        {2013: 28_484},  # yearly values (int, millions USD)
    ),
    (
        "Estimated Basel III Transitional Tier 1 Common Capital (with 2014 phase-ins)",
        "capital",
        [
            "estimated basel iii transitional tier1 common capital with 2014 phase-ins",
            "basel iii t1 transitional cap 2014 phase-ins",
        ],
        {2013: 28_886},
    ),
]

# Additional noisy metrics (distractors) to enlarge the search space
DISTRACTOR_METRICS: List[Tuple[str, str]] = [
    ("Basel I Risk-Weighted Assets", "risk"),
    ("Common Equity Tier 1 (CET1) Capital", "capital"),
    ("Total Assets", "balance_sheet"),
    ("Retail Loan Portfolio", "loans"),
    ("Wholesale Loan Portfolio", "loans"),
]

YEARS = [2011, 2012, 2013, 2014]

# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create / overwrite the SQLite DB at *db_path* with the augmented schema."""

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK enforcement for safety (SQLite off by default)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # 1. DDL – create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category_id INTEGER     NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE metric_aliases (
            metric_id INTEGER NOT NULL,
            alias     TEXT    NOT NULL,
            PRIMARY KEY (metric_id, alias),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );

        CREATE TABLE metric_values (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value     INTEGER NOT NULL,  -- in millions
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2. Insert category rows (deduplicated)
    # ---------------------------------------------------------------------
    known_categories = set(cat for _, cat, _, _ in CORE_METRICS) | {
        cat for _, cat in DISTRACTOR_METRICS
    }
    for cat in sorted(known_categories):
        cur.execute("INSERT INTO categories (name) VALUES (?);", (cat,))

    # Helper: map category name → id
    cur.execute("SELECT id, name FROM categories;")
    CAT_MAP = {name: cid for cid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Insert *core* metrics first (they are essential!)
    # ---------------------------------------------------------------------
    for name, cat, aliases, year_dict in CORE_METRICS:
        cur.execute(
            "INSERT INTO metrics (name, category_id) VALUES (?, ?);",
            (name, CAT_MAP[cat]),
        )
        metric_id = cur.lastrowid

        # Aliases
        for al in aliases:
            cur.execute(
                "INSERT INTO metric_aliases (metric_id, alias) VALUES (?, ?);",
                (metric_id, al.lower()),
            )

        # Values for specified years only
        for yr, val in year_dict.items():
            cur.execute(
                "INSERT INTO metric_values (metric_id, year, value) VALUES (?, ?, ?);",
                (metric_id, yr, val),
            )

    # ---------------------------------------------------------------------
    # 4. Insert *distractor* metrics
    # ---------------------------------------------------------------------
    for name, cat in DISTRACTOR_METRICS:
        cur.execute(
            "INSERT INTO metrics (name, category_id) VALUES (?, ?);",
            (name, CAT_MAP[cat]),
        )
        metric_id = cur.lastrowid

        # Basic alias: lowercase name w/o punctuation
        alias = name.lower().replace("(", "").replace(")", "")
        cur.execute(
            "INSERT INTO metric_aliases (metric_id, alias) VALUES (?, ?);",
            (metric_id, alias),
        )

        # Randomly generate values for each year to populate the table
        for yr in YEARS:
            # Keep values in a broad plausible range for the metric type
            base = random.randint(10_000, 500_000)
            cur.execute(
                "INSERT INTO metric_values (metric_id, year, value) VALUES (?, ?, ?);",
                (metric_id, yr, base),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic DB created at: {args.output}")


if __name__ == "__main__":
    main()
