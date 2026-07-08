import argparse
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the minimal version
created in step-2.  The goal is to introduce additional structure and
noise so that extracting the required figures (total non-interest income
for 2013 and 2012) becomes a multi-hop task.

Schema
======
1. income_categories
   • category_id  INTEGER  PRIMARY KEY
   • category     TEXT     – broad bucket (e.g. "interest", "noninterest")
   • subcategory  TEXT     – finer grain label (e.g. "total", "trading")

2. income_values
   • category_id      INTEGER  – FK to income_categories(category_id)
   • fiscal_year      INTEGER
   • amount_millions  INTEGER
   PRIMARY KEY (category_id, fiscal_year)

3. risk_metrics  (purely distractor data – **not** used in the solution)
   • metric_id    INTEGER  PRIMARY KEY
   • metric_name  TEXT
   • fiscal_year  INTEGER
   • value        REAL

Data Population Strategy
========================
•  A variety of income categories / sub-categories are inserted so the
   agent must pick the right one (category="noninterest", subcategory="total").
•  For each category we create synthetic amounts for a five-year window
   (2011-2015).  Only the two rows needed for the answer contain the
   authoritative figures (2013 → 286, 2012 → 272).  All other numbers are
   random (consistent but irrelevant).
•  Several risk metrics rows are inserted as decoys.

The DB is written to the file supplied via --output (defaults to
"synthetic_finance.db").
"""

# ---------------------------------------------------------------------------
# Helper data                                                         │
# ---------------------------------------------------------------------------

CATEGORY_DEFS: List[Tuple[str, str]] = [
    ("interest", "core"),
    ("interest", "trading"),
    ("noninterest", "total"),  # <-- relevant target
    ("noninterest", "trading"),
    ("fee", "service"),
]

YEARS = list(range(2011, 2016))  # 2011–2015 inclusive

# Authoritative target values (category = noninterest/total)
TARGET_AMOUNTS = {
    2013: 286,
    2012: 272,
}


# ---------------------------------------------------------------------------
# Build / populate DB                                                  │
# ---------------------------------------------------------------------------

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Fresh start
    cur.executescript(
        """
        DROP TABLE IF EXISTS income_values;
        DROP TABLE IF EXISTS income_categories;
        DROP TABLE IF EXISTS risk_metrics;
        """
    )

    cur.executescript(
        """
        CREATE TABLE income_categories (
            category_id INTEGER PRIMARY KEY,
            category     TEXT NOT NULL,
            subcategory  TEXT NOT NULL
        );

        CREATE TABLE income_values (
            category_id     INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (category_id, fiscal_year),
            FOREIGN KEY (category_id) REFERENCES income_categories(category_id)
        );

        CREATE TABLE risk_metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value       REAL NOT NULL
        );
        """
    )

    # Insert categories and remember ids
    category_ids = {}
    for category, subcat in CATEGORY_DEFS:
        cur.execute(
            "INSERT INTO income_categories (category, subcategory) VALUES (?, ?);",
            (category, subcat),
        )
        category_ids[(category, subcat)] = cur.lastrowid

    # Populate income_values
    rng = random.Random(42)  # deterministic noise
    for (category, subcat), cat_id in category_ids.items():
        for yr in YEARS:
            if (category, subcat) == ("noninterest", "total") and yr in TARGET_AMOUNTS:
                amt = TARGET_AMOUNTS[yr]
            else:
                # Generate a plausible but irrelevant figure (50–400)
                amt = rng.randint(50, 400)
            cur.execute(
                "INSERT INTO income_values (category_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
                (cat_id, yr, amt),
            )

    # Populate distractor risk metrics
    risk_names = ["VaR", "StressLoss", "LiquidityCoverage", "CET1"]
    for metric_name in risk_names:
        for yr in YEARS:
            val = round(rng.uniform(0.5, 10.0), 2)
            cur.execute(
                "INSERT INTO risk_metrics (metric_name, fiscal_year, value) VALUES (?, ?, ?);",
                (metric_name, yr, val),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Main entrypoint                                                      │
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
