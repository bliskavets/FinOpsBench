"""synthetic_db_generator_augmented.py

Augmented version of the synthetic finance database used in the WestRock
acquisition scenario.  This version intentionally introduces a more elaborate
schema and additional (mostly irrelevant) data so that tool-using agents must
traverse a slightly longer reasoning chain and cope with potential distractors.

Key design choices that add complexity while preserving answerability:

1. Allocation categories live in their own table (`allocation_categories`) with
   a boolean flag `is_intangible`.  The agent must therefore *first* find the
   IDs of goodwill and customer-relationship categories (or call a higher-level
   tool that hides the join).

2. All allocations – intangible or not – are now stored in a single
   `acquisition_allocations` table that references both the acquisition and the
   category.  This breaks the one-hop access pattern present in the v1 DB.

3. We seed several extra acquisitions and many allocation rows that are *not*
   used in computing the final answer, thereby increasing the search space.

The correct answer (non-intangible portion of the Star Pizza purchase price)
remains encoded identically to the v1 database – 34.6 − 24.8 − 2.2 = 7.6
million USD – but requires navigating the richer schema to derive.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from datetime import date

###############################################################################
# Data definitions (all amounts in **millions of U.S. dollars**)              #
###############################################################################

# ---------------------------------------------------------------------------
# Acquisition master data                                                    |
# ---------------------------------------------------------------------------
ACQUISITIONS = [
    # name,               purchase_price, closing_date,            segment
    ("Star Pizza",          34.6,           "2017-03-13",           "Corrugated Packaging"),
    ("Packaging Acquisition", 94.1,         "2016-01-19",           "Consumer Packaging"),
    ("SP Fiber",           278.8,          "2015-10-01",           "Pulp & Paper"),
    # Noise acquisitions (distractors)
    ("Alpha Box Corp",      55.0,           "2018-07-02",           "Corrugated Packaging"),
    ("Beta Display",        12.3,           "2019-09-30",           "Merchandising Displays"),
]

# ---------------------------------------------------------------------------
# Allocation categories                                                      |
# The *is_intangible* flag lets us mark which categories the question wants. |
# ---------------------------------------------------------------------------
ALLOCATION_CATEGORIES = [
    # name,                                  is_intangible
    ("goodwill",                              1),
    ("customer_relationship_intangibles",     1),
    ("trademarks_and_tradenames",             1),
    ("photo_library",                         1),

    # Tangible / other categories (noise)
    ("property_plant_and_equipment",          0),
    ("inventory",                             0),
    ("deferred_tax_liability",                0),
]

# Helper to look up the category ID during seeding
_category_id_cache: dict[str, int] = {}

# ---------------------------------------------------------------------------
# Allocation facts (in millions)                                             |
# Each tuple: (acquisition_name, category_name, amount)                      |
# ---------------------------------------------------------------------------
ALLOCATIONS = [
    # ── Star Pizza (the acquisition relevant for the answer) ─────────────
    ("Star Pizza", "customer_relationship_intangibles", 24.8),
    ("Star Pizza", "goodwill", 2.2),
    # add a couple of distraction allocations for Star Pizza
    ("Star Pizza", "inventory", 3.1),

    # ── Packaging Acquisition ─────────────────────────────────────────────
    ("Packaging Acquisition", "customer_relationship_intangibles", 10.5),
    ("Packaging Acquisition", "goodwill", 9.3),
    ("Packaging Acquisition", "property_plant_and_equipment", 55.0),

    # ── SP Fiber ──────────────────────────────────────────────────────────
    ("SP Fiber", "property_plant_and_equipment", 175.0),
    ("SP Fiber", "inventory", 18.2),

    # ── Noise acquisitions ───────────────────────────────────────────────
    ("Alpha Box Corp", "goodwill", 5.7),
    ("Alpha Box Corp", "property_plant_and_equipment", 41.2),
    ("Beta Display", "customer_relationship_intangibles", 4.6),
    ("Beta Display", "goodwill", 1.1),
]

###############################################################################
# Helpers                                                                    #
###############################################################################

def _ensure_parent_dirs(filepath: Path) -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)

###############################################################################
# Main – generate the SQLite DB                                              #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite database",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    _ensure_parent_dirs(db_path)
    if db_path.exists():
        db_path.unlink()  # ensure repeatability

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition                                                    |
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE acquisitions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            purchase_price REAL        NOT NULL,  -- in millions USD
            closing_date   TEXT        NOT NULL,  -- ISO yyyy-mm-dd
            segment        TEXT        NOT NULL
        );

        CREATE TABLE allocation_categories (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL,
            is_intangible INTEGER      NOT NULL CHECK(is_intangible IN (0,1))
        );

        CREATE TABLE acquisition_allocations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id  INTEGER NOT NULL REFERENCES acquisitions(id),
            category_id     INTEGER NOT NULL REFERENCES allocation_categories(id),
            amount          REAL    NOT NULL -- in millions USD
        );
        """
    )

    # ---------------------------------------------------------------------
    # Seed acquisitions                                                    |
    # ---------------------------------------------------------------------
    acq_name_to_id: dict[str, int] = {}
    for name, price, closing, segment in ACQUISITIONS:
        cur.execute(
            "INSERT INTO acquisitions (name, purchase_price, closing_date, segment)"
            " VALUES (?, ?, ?, ?);",
            (name, price, closing, segment),
        )
        acq_name_to_id[name] = cur.lastrowid

    # ---------------------------------------------------------------------
    # Seed allocation categories                                           |
    # ---------------------------------------------------------------------
    for cat_name, is_intang in ALLOCATION_CATEGORIES:
        cur.execute(
            "INSERT INTO allocation_categories (name, is_intangible) VALUES (?, ?);",
            (cat_name, is_intang),
        )
        _category_id_cache[cat_name] = cur.lastrowid

    # ---------------------------------------------------------------------
    # Seed allocation amounts                                              |
    # ---------------------------------------------------------------------
    for acq_name, cat_name, amount in ALLOCATIONS:
        acq_id = acq_name_to_id[acq_name]
        cat_id = _category_id_cache[cat_name]
        cur.execute(
            "INSERT INTO acquisition_allocations (acquisition_id, category_id, amount)"
            " VALUES (?, ?, ?);",
            (acq_id, cat_id, amount),
        )

    conn.commit()
    conn.close()

    print(f"Augmented synthetic DB written to: {db_path.resolve()}")


if __name__ == "__main__":
    main()
