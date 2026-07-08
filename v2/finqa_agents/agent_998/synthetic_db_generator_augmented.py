import argparse
import sqlite3
import random
from typing import Dict

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a noticeably more complex SQLite database
than the minimal version created in `synthetic_db_generator.py`.  The goal is
purely to lengthen the reasoning chain an agent must follow – **not** to change
the ground-truth numbers that underpin the correct answer.

Schema (three tables)
=====================
1. years
   • year_id      INTEGER  PRIMARY KEY
   • year_label   TEXT     UNIQUE                         -- e.g. "2004", "total"

2. categories
   • category_id  INTEGER  PRIMARY KEY
   • name         TEXT     UNIQUE                         -- e.g. "core", "misc", "regional"

3. receipts
   • receipt_id   INTEGER  PRIMARY KEY
   • year_id      INTEGER  REFERENCES years(year_id)
   • category_id  INTEGER  REFERENCES categories(category_id)
   • amount_thousand_usd INTEGER NOT NULL                 -- stored **in thousands USD**

Design notes
============
• The authoritative values needed to answer the target question are stored
  *only* under the category named "core".
• Additional categories ("misc", "regional") contain random noise values so that
  naïve aggregation across **all** categories will lead to an incorrect result.
• Including the super-aggregate "total" as a pseudo-year avoids having to
  compute totals on the fly while keeping the path to the answer consistent with
  the original environment.
"""

CORE_DATA: Dict[str, int] = {
    "2003": 459_188,
    "2004": 439_959,
    "2005": 409_670,
    "2006": 363_010,
    "2007": 303_085,
    "thereafter": 1_102_597,
    "total": 3_077_509,
}

ADDITIONAL_CATEGORIES = ["misc", "regional"]
RANDOM_SEED = 42  # determinism for reproducibility
random.seed(RANDOM_SEED)


def _drop_existing(cur: sqlite3.Cursor):
    cur.execute("DROP TABLE IF EXISTS receipts")
    cur.execute("DROP TABLE IF EXISTS years")
    cur.execute("DROP TABLE IF EXISTS categories")


def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE years (
            year_id     INTEGER PRIMARY KEY,
            year_label  TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE receipts (
            receipt_id           INTEGER PRIMARY KEY,
            year_id              INTEGER NOT NULL,
            category_id          INTEGER NOT NULL,
            amount_thousand_usd  INTEGER NOT NULL,
            FOREIGN KEY(year_id)     REFERENCES years(year_id),
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        )
        """
    )


def _populate(cur: sqlite3.Cursor):
    # 1. Insert categories ---------------------------------------------------
    categories = ["core"] + ADDITIONAL_CATEGORIES
    for name in categories:
        cur.execute("INSERT INTO categories(name) VALUES (?)", (name,))

    # Map category name -> id for convenience
    cur.execute("SELECT category_id, name FROM categories")
    category_id_map = {name: cid for cid, name in cur.fetchall()}

    # 2. Insert years --------------------------------------------------------
    for year_label in CORE_DATA.keys():
        cur.execute("INSERT INTO years(year_label) VALUES (?)", (year_label,))

    # Map year label -> id
    cur.execute("SELECT year_id, year_label FROM years")
    year_id_map = {label: yid for yid, label in cur.fetchall()}

    # 3. Insert receipts -----------------------------------------------------
    # 3a. Core (truthful) data
    for year_label, amount in CORE_DATA.items():
        cur.execute(
            "INSERT INTO receipts(year_id, category_id, amount_thousand_usd) VALUES (?, ?, ?)",
            (year_id_map[year_label], category_id_map["core"], amount),
        )

    # 3b. Noise data for additional categories (random values of similar scale)
    for cat in ADDITIONAL_CATEGORIES:
        for year_label in CORE_DATA.keys():
            # Generate a random positive amount roughly within ±50% of the core amount
            core_amt = CORE_DATA[year_label]
            noise_amt = int(core_amt * random.uniform(0.5, 1.5))
            cur.execute(
                "INSERT INTO receipts(year_id, category_id, amount_thousand_usd) VALUES (?, ?, ?)",
                (year_id_map[year_label], category_id_map[cat], noise_amt),
            )


def build_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _drop_existing(cur)
    _create_schema(cur)
    _populate(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database "
        "containing multi-category future rental receipts data.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
