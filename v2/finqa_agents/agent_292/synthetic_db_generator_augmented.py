import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Finance DB Generator
---------------------------------------

This script builds a *richer* SQLite database than the minimal version used
in earlier steps.  The schema is deliberately decomposed so that retrieving
information for the purchase-commitments question requires the user (or an
agent) to reason across multiple tables instead of querying a single, highly
informative table.

Key design choices that add complexity while keeping the ground-truth answer
reachable:

1.  Year-specific commitments are **not** stored directly in a single table
    that can be queried with one column filter.  Instead, each year is broken
    down into several components (e.g. "fiber", "energy", "other") which live
    in `commitments_breakdown`.  Summing those rows is required to obtain the
    year total.

2.  Grand totals ("total", "thereafter") are stored in a separate summary
    table so that they are still available to an agent that prefers to fetch
    them rather than recompute them.

3.  Additional, entirely *irrelevant* tables (e.g. `operating_expenses`) are
    included to serve as distractions for less disciplined agents.

The database remains fully deterministic so tests are reproducible.
"""

BASE_YEAR_AMOUNTS = {
    "2016": 95.3,
    "2017": 60.3,
    "2018": 28.0,
    "2019": 28.0,
    "2020": 23.4,
}

THEREAFTER_AMOUNT = 77.0
TOTAL_AMOUNT = 312.0

# Components used to split each year's obligation.  Percentages add up to 1.0
COMPONENT_SPLITS = {
    "fiber": 0.50,
    "energy": 0.30,
    "other": 0.20,
}

# A couple of fake operating expense numbers to populate a decoy table
OPERATING_EXPENSES = {
    2014: 150.7,
    2015: 162.4,
    2016: 170.1,
    2017: 175.9,
}


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ----------------------------
    #   Drop old tables if exist
    # ----------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS commitments_breakdown;
        DROP TABLE IF EXISTS commitments_summary;
        DROP TABLE IF EXISTS operating_expenses;
        """
    )

    # ----------------------------------
    #   commitments_breakdown
    # ----------------------------------
    cur.execute(
        """
        CREATE TABLE commitments_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year TEXT NOT NULL,
            component TEXT NOT NULL,
            amount REAL NOT NULL      -- dollars in millions
        )
        """
    )

    # Populate breakdown rows
    for year, total in BASE_YEAR_AMOUNTS.items():
        for component, pct in COMPONENT_SPLITS.items():
            amount = round(total * pct, 2)
            cur.execute(
                "INSERT INTO commitments_breakdown(year, component, amount) VALUES (?, ?, ?)",
                (year, component, amount),
            )

    # Add some *extra* years that are irrelevant (noise)
    for noise_year in ("2021", "2022"):
        for component, pct in COMPONENT_SPLITS.items():
            amount = round(random.uniform(10.0, 40.0) * pct, 2)
            cur.execute(
                "INSERT INTO commitments_breakdown(year, component, amount) VALUES (?, ?, ?)",
                (noise_year, component, amount),
            )

    # ----------------------------------
    #   commitments_summary
    # ----------------------------------
    cur.execute(
        """
        CREATE TABLE commitments_summary (
            category TEXT PRIMARY KEY,   -- e.g. 'thereafter', 'total'
            amount   REAL NOT NULL      -- dollars in millions
        )
        """
    )

    cur.executemany(
        "INSERT INTO commitments_summary(category, amount) VALUES(?, ?)",
        [("thereafter", THEREAFTER_AMOUNT), ("total", TOTAL_AMOUNT)],
    )

    # ----------------------------------
    #   operating_expenses  (decoy)
    # ----------------------------------
    cur.execute(
        """
        CREATE TABLE operating_expenses (
            fiscal_year INTEGER PRIMARY KEY,
            amount      REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO operating_expenses(fiscal_year, amount) VALUES(?, ?)",
        list(OPERATING_EXPENSES.items()),
    )

    conn.commit()
    conn.close()


# ------------------
#   CLI Entrypoint
# ------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the augmented SQLite database",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
