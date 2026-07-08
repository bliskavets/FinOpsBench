"""synthetic_db_generator_augmented.py

Creates an *augmented* SQLite database that is intentionally more complex
than the minimal version built by `synthetic_db_generator.py`.  The extra
complexity (additional tables, relations, and distractor data) is meant to
introduce longer reasoning paths for agents, while still preserving a clear
route to obtain the required figures for:
    – category: "held for investment"
    – years:    2017 and 2018

Schema overview
===============
1. categories
   ------------
   id              INTEGER PRIMARY KEY
   name            TEXT UNIQUE NOT NULL          -- e.g. "held for investment"
   classification   TEXT                         -- e.g. "lending commitments"

2. business_segments (pure distractor for this task)
   ------------------
   id              INTEGER PRIMARY KEY
   name            TEXT UNIQUE NOT NULL          -- e.g. "Investment Banking"

3. category_segment_map (many-to-many)
   -----------------------
   category_id     INTEGER  REFERENCES categories(id)
   segment_id      INTEGER  REFERENCES business_segments(id)
   PRIMARY KEY (category_id, segment_id)

4. yearly_balances
   ----------------
   id              INTEGER PRIMARY KEY
   category_id     INTEGER  REFERENCES categories(id)
   fiscal_year     INTEGER CHECK(fiscal_year >= 2000)
   amount_millions INTEGER                         -- stored as an *integer*
   source          TEXT DEFAULT '10-K extract'     -- provenance metadata
   notes           TEXT                            -- optional free-form comments
   UNIQUE (category_id, fiscal_year)

Only the two relevant rows (held-for-investment, 2017 & 2018) are actually
needed for the target question, but we insert a variety of irrelevant rows and
extra categories/segments/years so that agents must filter correctly.

The resulting SQLite file defaults to `synthetic_finance.db`, but the path can
be overridden via the --output CLI argument.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

_RANDOM_SEED = 42  # deterministic noise so CI runs are reproducible
random.seed(_RANDOM_SEED)


def _execute_script(conn: sqlite3.Connection, script: str) -> None:
    """Execute a multi-statement SQL script with PRAGMA foreign_keys on."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(script)
    conn.commit()


# ---------------------------------------------------------------------------
# Core DB builder
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path) -> None:  # noqa: D401
    """Create the augmented finance DB at *db_path* (overwrites if exists)."""

    # Ensure parent directories exist so tests can point to tmp paths
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)

    # 1) Build the schema -----------------------------------------------------------------
    schema_sql = """
    DROP TABLE IF EXISTS yearly_balances;
    DROP TABLE IF EXISTS category_segment_map;
    DROP TABLE IF EXISTS business_segments;
    DROP TABLE IF EXISTS categories;

    CREATE TABLE categories (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        name           TEXT UNIQUE NOT NULL,
        classification TEXT
    );

    CREATE TABLE business_segments (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE category_segment_map (
        category_id INTEGER REFERENCES categories(id),
        segment_id  INTEGER REFERENCES business_segments(id),
        PRIMARY KEY (category_id, segment_id)
    );

    CREATE TABLE yearly_balances (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id     INTEGER NOT NULL REFERENCES categories(id),
        fiscal_year     INTEGER NOT NULL CHECK(fiscal_year >= 2000),
        amount_millions INTEGER NOT NULL,
        source          TEXT DEFAULT '10-K extract',
        notes           TEXT,
        UNIQUE (category_id, fiscal_year)
    );
    """
    _execute_script(conn, schema_sql)

    # 2) Populate lookup tables ------------------------------------------------------------
    categories = [
        ("held for investment", "lending commitments"),
        ("held for sale", "lending commitments"),
        ("at fair value", "lending commitments"),
        # more distractors
        ("warehouse financing", "contingent financing"),
        ("letters of credit", "off balance sheet"),
    ]

    business_segments = [
        "Investment Banking",
        "Global Markets",
        "Asset Management",
        "Consumer & Wealth Management",
        "Investing & Lending",  # the relevant one but not critically needed
    ]

    # Insert categories
    conn.executemany(
        "INSERT INTO categories (name, classification) VALUES (?, ?);",
        categories,
    )

    # Insert business segments
    conn.executemany(
        "INSERT INTO business_segments (name) VALUES (?);",
        [(name,) for name in business_segments],
    )

    # Cross-link categories ↔ segments randomly (pure noise for question) --------------
    cur = conn.cursor()
    cur.execute("SELECT id FROM categories;")
    cat_ids: List[int] = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM business_segments;")
    seg_ids: List[int] = [row[0] for row in cur.fetchall()]

    mappings: List[Tuple[int, int]] = []
    for c_id in cat_ids:
        # each category belongs to 1-3 random segments
        for s_id in random.sample(seg_ids, k=random.randint(1, 3)):
            mappings.append((c_id, s_id))

    conn.executemany(
        "INSERT INTO category_segment_map (category_id, segment_id) VALUES (?, ?);",
        mappings,
    )

    # 3) Populate yearly_balances ---------------------------------------------------------
    # Helper to fetch category_id by name
    def get_cat_id(name: str) -> int:
        res = conn.execute("SELECT id FROM categories WHERE name = ?;", (name,)).fetchone()
        if res is None:
            raise KeyError(f"Category '{name}' not found – logic error in generator.")
        return int(res[0])

    data_rows: List[Tuple[int, int, int, str]] = []  # (cat_id, year, amount, note)

    # Required task-critical rows ------------------------------------------------------
    data_rows.append((get_cat_id("held for investment"), 2018, 120_997, "figure for 2018"))
    data_rows.append((get_cat_id("held for investment"), 2017, 124_504, "figure for 2017"))

    # Add noise rows for the same category (other years)
    data_rows.extend(
        (
            get_cat_id("held for investment"),
            yr,
            amt,
            "historical / forward looking noise"
        )
        for yr, amt in [
            (2016, 115_000),
            (2019, 118_500),
            (2020, 121_250),
        ]
    )

    # Insert other categories across multiple years (distractors) --------------------
    random_noise: List[Tuple[str, List[Tuple[int, int]]]] = [
        (
            "held for sale",
            [(2016, 7_950), (2017, 9_838), (2018, 8_602), (2019, 8_100)],
        ),
        (
            "at fair value",
            [(2017, 9_404), (2018, 7_983), (2019, 8_350)],
        ),
        (
            "warehouse financing",
            [(2018, 5_000), (2019, 5_450)],
        ),
        (
            "letters of credit",
            [(2018, 1_200), (2019, 1_260)],
        ),
    ]

    for cat_name, yearly_list in random_noise:
        c_id = get_cat_id(cat_name)
        for yr, amt in yearly_list:
            note = f"{cat_name} noise data"
            data_rows.append((c_id, yr, amt, note))

    # Bulk insert
    conn.executemany(
        """
        INSERT INTO yearly_balances (category_id, fiscal_year, amount_millions, notes)
        VALUES (?, ?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:  # noqa: D401
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file (default: synthetic_finance.db)",
    )
    return parser.parse_args()


def main() -> None:  # noqa: D401
    args = parse_args()
    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
