import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
This augmented synthetic-database generator builds a more complex schema than the
minimal version.  The information required to answer the task (annual interest
expense figures for 2005 and 2006) is now *hidden* in quarterly slices that must
be aggregated.  Additional, irrelevant metrics are inserted to increase noise.
The correct answer is still derivable, but an agent has to:
  • retrieve four quarterly values for 2005 and sum them
  • retrieve four quarterly values for 2006 and sum them
  • compute the percentage change
"""

DB_DEFAULT_NAME = "synthetic_finance.db"

# -------- Data used for the ground-truth path ---------
# Quarterly breakdowns that sum exactly to the known annual totals
INTEREST_EXPENSE_QUARTERLY: List[Tuple[int, int, float]] = [
    # year, quarter, expense (in millions USD)
    (2005, 1, 25.5),
    (2005, 2, 28.9),
    (2005, 3, 30.0),
    (2005, 4, 32.0),  # total 116.4

    (2006, 1, 30.0),
    (2006, 2, 32.0),
    (2006, 3, 36.0),
    (2006, 4, 36.4),  # total 134.4

    (2007, 1, 35.0),
    (2007, 2, 37.0),
    (2007, 3, 38.0),
    (2007, 4, 39.4),  # total 149.4
]

# Some extra fiscal years for distraction
EXTRA_YEARS = [2004, 2008, 2009]

# Irrelevant metric names
OTHER_METRICS = [
    "cash_flow_from_operations",
    "capital_expenditures",
    "gross_margin",
    "research_and_development",
]


# -------- Helper functions ---------

def _create_tables(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year INTEGER PRIMARY KEY,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_expense_quarterly (
            year INTEGER,
            quarter INTEGER CHECK(quarter BETWEEN 1 AND 4),
            expense REAL NOT NULL,
            PRIMARY KEY (year, quarter),
            FOREIGN KEY (year) REFERENCES fiscal_years(year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE other_metrics (
            year INTEGER,
            metric_name TEXT,
            value REAL,
            FOREIGN KEY (year) REFERENCES fiscal_years(year)
        );
        """
    )


def _populate_fiscal_years(cur: sqlite3.Cursor):
    years = set([row[0] for row in INTEREST_EXPENSE_QUARTERLY]) | set(EXTRA_YEARS)
    cur.executemany(
        "INSERT INTO fiscal_years (year, description) VALUES (?, ?);",
        [(y, f"Fiscal year {y}") for y in years],
    )


def _populate_interest_expense(cur: sqlite3.Cursor):
    cur.executemany(
        """
        INSERT INTO interest_expense_quarterly (year, quarter, expense)
        VALUES (?, ?, ?);
        """,
        INTEREST_EXPENSE_QUARTERLY,
    )


def _random_float(min_val: float, max_val: float) -> float:
    return round(random.uniform(min_val, max_val), 2)


def _populate_other_metrics(cur: sqlite3.Cursor):
    all_years = [row[0] for row in cur.execute("SELECT year FROM fiscal_years;")]
    records = []
    for year in all_years:
        for metric in OTHER_METRICS:
            # Generate semi-plausible random values
            records.append((year, metric, _random_float(10.0, 500.0)))
    cur.executemany(
        "INSERT INTO other_metrics (year, metric_name, value) VALUES (?, ?, ?);",
        records,
    )


# -------- Main generator entry-point ---------

def create_augmented_db(path: str):
    # Ensure idempotency: remove old db if it exists
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_tables(cur)
    _populate_fiscal_years(cur)
    _populate_interest_expense(cur)
    _populate_other_metrics(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_NAME,
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
