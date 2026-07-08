import argparse
import os
import random
import sqlite3
from typing import Dict, List, Union

"""
-------------------------------------------------------------------------------
Synthetic Finance Database – Augmented Version
-------------------------------------------------------------------------------
This generator builds a considerably more involved SQLite database than the
initial one.  The schema is normalised and contains additional, intentionally
irrelevant information so that a reasoning agent must navigate multiple hops
(and avoid distractions) to obtain the figures required for the question.

Schema overview
===============
1. years
   + year_id  INTEGER PRIMARY KEY
   + label    TEXT UNIQUE   ("2016", "thereafter", etc.)

2. obligation_types
   + type_id  INTEGER PRIMARY KEY
   + name     TEXT UNIQUE   ("lease", "purchase", "capital", ...)
   + included_in_total INTEGER  -- 1 if the amount is part of the company’s
                                  definition of "total future minimum
                                  commitments", else 0.

3. obligations
   + year_id  INTEGER  REFERENCES years(year_id)
   + type_id  INTEGER  REFERENCES obligation_types(type_id)
   + amount_millions REAL
   PRIMARY KEY (year_id, type_id)

4. totals  (pre-computed to speed up queries from higher-level tools)
   + year_id  INTEGER PRIMARY KEY  REFERENCES years(year_id)
   + total_millions REAL

The *totals* table contains the same figures that appear in the company’s
footnote disclosure and therefore matches the public tools’ notion of the
"whole" denominator for the percentage calculation.  It is also possible to
re-derive these totals on the fly by summing *obligations* where
`included_in_total = 1`, but providing a redundant table increases the
opportunity for tool-design variations and agent errors.
-------------------------------------------------------------------------------
"""

# ----------------------------------------------------------------------------
# Core data taken from the disclosure (values are in millions of USD)
# ----------------------------------------------------------------------------
LEASE_DATA: Dict[str, Union[int, float]] = {
    "2015": 142,
    "2016": 106,
    "2017": 84,
    "2018": 63,
    "2019": 45,
    "thereafter": 91,
}

PURCHASE_DATA: Dict[str, Union[int, float]] = {
    "2015": 3266,
    "2016": 761,
    "2017": 583,
    "2018": 463,
    "2019": 422,
    "thereafter": 1690,
}

TOTALS_DATA: Dict[str, Union[int, float]] = {
    "2015": 3408,
    "2016": 867,
    "2017": 667,
    "2018": 526,
    "2019": 467,
    "thereafter": 1781,
}

# Additional obligation categories that are *not* included in TOTALS_DATA and
# therefore act as red-herrings for an LLM.  Random values are generated to
# populate these categories for a broader date range.
ADDITIONAL_CATEGORIES: List[str] = [
    "capital",      # hypothetical capital commitments
    "maintenance",  # long-term maintenance service contracts
    "misc",         # miscellaneous small obligations
]

EXTRA_YEARS: List[str] = [str(y) for y in range(2012, 2022) if str(y) not in TOTALS_DATA]  # 2012-2014 & 2020-2021


def build_db(db_path: str) -> None:
    """Create the SQLite database with the augmented schema and data."""
    # Ensure target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY,
            label   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS obligation_types (
            type_id INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL,
            included_in_total INTEGER NOT NULL CHECK (included_in_total IN (0,1))
        );

        CREATE TABLE IF NOT EXISTS obligations (
            year_id INTEGER NOT NULL REFERENCES years(year_id),
            type_id INTEGER NOT NULL REFERENCES obligation_types(type_id),
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year_id, type_id)
        );

        CREATE TABLE IF NOT EXISTS totals (
            year_id INTEGER PRIMARY KEY REFERENCES years(year_id),
            total_millions REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference tables (years & obligation_types)
    # ------------------------------------------------------------------
    all_year_labels = sorted({*LEASE_DATA.keys(), *PURCHASE_DATA.keys(), *EXTRA_YEARS})
    cur.executemany(
        "INSERT OR IGNORE INTO years(label) VALUES (?);",
        [(y,) for y in all_year_labels],
    )

    # Insert obligation categories.  Only "lease" and "purchase" are counted in
    # the official totals.  The extra categories are flagged `included_in_total = 0`.
    obligation_type_records = [
        ("lease", 1),
        ("purchase", 1),
        *[(cat, 0) for cat in ADDITIONAL_CATEGORIES],
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO obligation_types(name, included_in_total) VALUES (?, ?);",
        obligation_type_records,
    )

    # Helper maps to translate names -> ids (to speed up row insertion below)
    cur.execute("SELECT type_id, name FROM obligation_types;")
    type_id_map = {name: type_id for type_id, name in cur.fetchall()}

    cur.execute("SELECT year_id, label FROM years;")
    year_id_map = {label: year_id for year_id, label in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert obligations for core categories (lease & purchase)
    # ------------------------------------------------------------------
    obligations_rows = []
    for year_label, amount in LEASE_DATA.items():
        obligations_rows.append((year_id_map[year_label], type_id_map["lease"], amount))

    for year_label, amount in PURCHASE_DATA.items():
        obligations_rows.append((year_id_map[year_label], type_id_map["purchase"], amount))

    # Insert random obligations for the red-herring categories across all years
    rng = random.Random(42)  # deterministic seed for reproducibility
    for year_label in all_year_labels:
        for cat in ADDITIONAL_CATEGORIES:
            random_amount = round(rng.uniform(10, 500), 2)
            obligations_rows.append((year_id_map[year_label], type_id_map[cat], random_amount))

    cur.executemany(
        "INSERT OR REPLACE INTO obligations(year_id, type_id, amount_millions) VALUES (?, ?, ?);",
        obligations_rows,
    )

    # ------------------------------------------------------------------
    # Populate totals table (only for years where the disclosure provides data)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT OR REPLACE INTO totals(year_id, total_millions) VALUES (?, ?);",
        [(year_id_map[y], amt) for y, amt in TOTALS_DATA.items()],
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
