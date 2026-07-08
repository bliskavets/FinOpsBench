import argparse
import sqlite3
import os
from typing import List, Dict, Tuple

"""
Synthetic Database Generator (Augmented Version)
------------------------------------------------
This version builds a *richer* SQLite schema for the corporate-expense scenario
so that an agent has to perform several hops to obtain the information needed
for the final answer.

Schema
======
1. fiscal_years
   id   INTEGER PRIMARY KEY AUTOINCREMENT
   year INTEGER UNIQUE NOT NULL                 -- e.g. 2015, 2016

2. expense_categories
   id   INTEGER PRIMARY KEY AUTOINCREMENT
   name TEXT UNIQUE NOT NULL                    -- e.g. "general and administrative expense"

3. expense_amounts
   id              INTEGER PRIMARY KEY AUTOINCREMENT
   category_id     INTEGER NOT NULL             -- FK → expense_categories.id
   fiscal_year_id  INTEGER NOT NULL             -- FK → fiscal_years.id
   amount_cents    INTEGER NOT NULL             -- stored in CENTS; expenses are NEGATIVE

The table *expense_amounts* holds many categories and many fiscal years so that
an agent must correctly locate the right records amongst distractors.
"""

###############################################################################
#                              DATA DEFINITION                                #
###############################################################################

years: List[int] = [2014, 2015, 2016, 2017, 2018]

# Primary category actually needed to answer the question
TARGET_CATEGORY = "general and administrative expense"

# Additional decoy categories (to increase environment complexity)
ADDITIONAL_CATEGORIES: List[str] = [
    "marketing expense",
    "research and development expense",
    "cost of goods sold",
    "interest expense",
    "other operating expense",
    "defined benefit plan income",
    "depreciation expense",
    "amortization expense",
    "impairment charges",
]

# Combine while ensuring uniqueness
all_categories: List[str] = [TARGET_CATEGORY] + ADDITIONAL_CATEGORIES

# Helper: build dollar amounts (in millions) for each category & year.
#   For the target category we hard-code the real values from the scenario.
#   For all other categories we generate reasonable but irrelevant numbers.

def build_amount_map() -> Dict[Tuple[str, int], float]:
    """Return mapping (category_name, year) → amount_in_millions (may be negative)."""
    amounts: Dict[Tuple[str, int], float] = {}

    # 1. Hard-code the truth for the target category
    amounts[(TARGET_CATEGORY, 2015)] = -70.1  # in millions
    amounts[(TARGET_CATEGORY, 2016)] = -80.9

    # 2. Populate the remaining (category, year) pairs with decoy data
    import random

    random.seed(42)  # determinism for reproducibility

    for cat in all_categories:
        for yr in years:
            if (cat, yr) in amounts:
                continue  # Skip truth values already filled

            # Simple deterministic pseudo-random formula: base +- jitter
            base = (hash(cat) % 40) + 20      # base magnitude between 20 and 59
            sign = -1 if "income" not in cat else 1  # income is positive, expenses negative
            # add a tiny jitter per year so it is not constant across yrs
            jitter = (yr % 10) * 0.3
            amounts[(cat, yr)] = sign * (base + jitter)
    return amounts

###############################################################################
#                               DB  BUILDER                                   #
###############################################################################

def dollars_millions_to_cents(amount_millions: float) -> int:
    """Convert an amount expressed in *millions of dollars* to integer cents."""
    dollars = amount_millions * 1_000_000  # → dollars
    cents = int(round(dollars * 100))      # → integer cents
    return cents


def build_database(db_path: str):
    # Remove existing file, if any, for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE expense_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE expense_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            fiscal_year_id  INTEGER NOT NULL,
            amount_cents    INTEGER NOT NULL,
            FOREIGN KEY(category_id)    REFERENCES expense_categories(id),
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2. Populate fiscal_years and categories
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO fiscal_years (year) VALUES (?);",
        [(yr,) for yr in years],
    )

    cur.executemany(
        "INSERT INTO expense_categories (name) VALUES (?);",
        [(name,) for name in all_categories],
    )

    # Create helper maps for FK look-ups
    cur.execute("SELECT id, year FROM fiscal_years;")
    year_to_id = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM expense_categories;")
    cat_to_id = {row[1]: row[0] for row in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Populate expense_amounts
    # ---------------------------------------------------------------------
    amount_map = build_amount_map()
    rows_to_insert: List[Tuple[int, int, int]] = []
    for (cat, yr), amt_millions in amount_map.items():
        category_id = cat_to_id[cat]
        fiscal_year_id = year_to_id[yr]
        cents = dollars_millions_to_cents(amt_millions)
        rows_to_insert.append((category_id, fiscal_year_id, cents))

    cur.executemany(
        "INSERT INTO expense_amounts (category_id, fiscal_year_id, amount_cents) VALUES (?, ?, ?);",
        rows_to_insert,
    )

    conn.commit()
    conn.close()

###############################################################################
#                                   MAIN                                      #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic_finance.db with distractor data for agentic evaluation.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite DB should be written.",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
