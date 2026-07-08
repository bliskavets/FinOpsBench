import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite database than the minimal one created in
step-2.  The goal of the augmented version is to increase the amount of
irrelevant information and to spread the relevant information across several
related tables so that multi-hop reasoning is required.

Schema (augmented version)
--------------------------
companies(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
)

business_units(
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id)
)

categories(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
)

expenses(
    id INTEGER PRIMARY KEY,
    business_unit_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    amount_millions REAL NOT NULL,
    FOREIGN KEY(business_unit_id) REFERENCES business_units(id),
    FOREIGN KEY(category_id)     REFERENCES categories(id)
)

currency_rates(   -- a full distraction table, *never* needed for the answer
    id INTEGER PRIMARY KEY,
    year INTEGER NOT NULL,
    currency TEXT NOT NULL,
    usd_rate REAL NOT NULL   -- how many local currency units per USD
)

Key design decisions
--------------------
1.  The *actual* numbers we care about (information-technology-integration
    expenses for 2006–2008) are split across *two* business units
    ("Corporate" and "EMEA").  In order to obtain the correct yearly amount an
    agent must aggregate across these units.
2.  Every other category is populated with noisy data for multiple years and
    units so that a naive agent that fetches a single row will likely fail.
3.  A totally irrelevant table `currency_rates` is added to increase the size
    of the schema and the temptation to do unnecessary work.
"""

# ---------------------------------------------------------------------------
# Helper functions for populating the DB with random noise (distractors)
# ---------------------------------------------------------------------------
RANDOM_CATEGORIES = [
    "consulting and professional fees",
    "employee severance and retention",
    "in-process research & development",
    "integration personnel",
    "facility and employee relocation",
    "distributor acquisitions",
    "sales agent and lease contract terminations",
    "other",
]

BUSINESS_UNIT_NAMES = [
    "Corporate",
    "North America",
    "EMEA",
    "APAC",
]

YEARS = [2006, 2007, 2008]


def generate_noise_expenses(unit_ids: List[int], category_ids: List[int]) -> List[Tuple[int, int, int, float]]:
    """Create a list of random (business_unit_id, category_id, year, amount) rows."""
    rows = []
    rng = random.Random(42)
    for bu_id in unit_ids:
        for cat_id in category_ids:
            for yr in YEARS:
                amount = round(rng.uniform(0.5, 50.0), 2)
                rows.append((bu_id, cat_id, yr, amount))
    return rows


# ---------------------------------------------------------------------------
# Core generator logic
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Create tables
    # -------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY,
            business_unit_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(business_unit_id) REFERENCES business_units(id),
            FOREIGN KEY(category_id)     REFERENCES categories(id)
        );

        CREATE TABLE currency_rates (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL
        );
        """
    )

    # -------------------------------------------------------------------
    # Seed reference data: companies, units, categories
    # -------------------------------------------------------------------
    cur.execute("INSERT INTO companies (id, name) VALUES (1, 'Zimmer Holdings Inc.');")

    # Insert business units
    bu_rows = [(idx + 1, 1, name) for idx, name in enumerate(BUSINESS_UNIT_NAMES)]
    cur.executemany("INSERT INTO business_units (id, company_id, name) VALUES (?, ?, ?);", bu_rows)

    # Insert categories (noise + the relevant one)
    all_categories = RANDOM_CATEGORIES + ["information technology integration"]
    cat_rows = [(idx + 1, name) for idx, name in enumerate(all_categories)]
    cur.executemany("INSERT INTO categories (id, name) VALUES (?, ?);", cat_rows)

    # Helper: dictionaries for id lookup
    cat_name_to_id = {name: idx + 1 for idx, name in enumerate(all_categories)}
    bu_name_to_id = {name: idx + 1 for idx, name in enumerate(BUSINESS_UNIT_NAMES)}

    # -------------------------------------------------------------------
    # Insert NOISE expenses for every random category & unit & year
    # -------------------------------------------------------------------
    noise_cat_ids = [cat_name_to_id[name] for name in RANDOM_CATEGORIES]
    unit_ids = list(bu_name_to_id.values())

    noise_rows = generate_noise_expenses(unit_ids, noise_cat_ids)
    cur.executemany(
        "INSERT INTO expenses (business_unit_id, category_id, year, amount_millions) VALUES (?, ?, ?, ?);",
        noise_rows,
    )

    # -------------------------------------------------------------------
    # Insert the TRUE data (split across two business units)
    #    Year 2006: 3.0  -> 1.2 (Corporate) + 1.8 (EMEA)
    #    Year 2007: 2.6  -> 1.1 (Corporate) + 1.5 (EMEA)
    #    Year 2008: 0.9  -> 0.4 (Corporate) + 0.5 (EMEA)
    # -------------------------------------------------------------------
    iti_cat_id = cat_name_to_id["information technology integration"]
    true_rows = [
        (bu_name_to_id["Corporate"], iti_cat_id, 2006, 1.2),
        (bu_name_to_id["EMEA"],      iti_cat_id, 2006, 1.8),
        (bu_name_to_id["Corporate"], iti_cat_id, 2007, 1.1),
        (bu_name_to_id["EMEA"],      iti_cat_id, 2007, 1.5),
        (bu_name_to_id["Corporate"], iti_cat_id, 2008, 0.4),
        (bu_name_to_id["EMEA"],      iti_cat_id, 2008, 0.5),
    ]
    cur.executemany(
        "INSERT INTO expenses (business_unit_id, category_id, year, amount_millions) VALUES (?, ?, ?, ?);",
        true_rows,
    )

    # -------------------------------------------------------------------
    # Insert distractor currency rates
    # -------------------------------------------------------------------
    currency_rows = []
    for yr in YEARS:
        for ccy in ["EUR", "GBP", "JPY", "CHF"]:
            rate = round(random.uniform(0.5, 2.0), 4)
            currency_rows.append((yr, ccy, rate))
    cur.executemany(
        "INSERT INTO currency_rates (year, currency, usd_rate) VALUES (?, ?, ?);",
        currency_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path for the SQLite database")
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
