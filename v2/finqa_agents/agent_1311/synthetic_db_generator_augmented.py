import argparse
import sqlite3
import os

"""
synthetic_db_generator_augmented.py
==================================
Creates a *richer* SQLite database that models year-over-year percentage
changes for multiple financial metrics, not just depreciation.  Irrelevant
additional entities and records are inserted to make the environment more
realistic – and more challenging for an agent – while still preserving the
facts required to answer the original question:
    • Depreciation was up 7 % in 2014 vs 2013
    • Depreciation was up 1 % in 2013 vs 2012

Schema (augmented)
------------------
1. years
       id       INTEGER PRIMARY KEY
       year     INTEGER UNIQUE            – e.g. 2014

2. metrics
       id       INTEGER PRIMARY KEY
       name     TEXT UNIQUE              – e.g. "depreciation", "revenue"

3. year_over_year_changes
       id                  INTEGER PRIMARY KEY
       metric_id           INTEGER  – FK → metrics.id
       year_id             INTEGER  – FK → years.id      (the *current* year)
       compare_to_year_id  INTEGER  – FK → years.id      (the base year)
       percent_change      INTEGER  – signed integer, e.g. 7 means +7 %

4. expense_breakdown  (irrelevant noise but realistic)
       id          INTEGER PRIMARY KEY
       year_id     INTEGER        – FK → years.id
       category    TEXT           – e.g. "fuel", "taxes"
       amount_musd REAL           – amount in million USD

Only table #3 is needed for the task, but the others add decoys.
"""

YEARS = list(range(2011, 2017))  # 2011–2016 inclusive for extra noise

METRICS = [
    "depreciation",
    "revenue",
    "operating_expenses",
    "net_income",
]

# Hand-coded deterministic data so the DB is identical on every run.
YOY_CHANGES = [
    # metric,  year, compare_to_year, percent_change
    ("depreciation", 2014, 2013, 7),   # essential
    ("depreciation", 2013, 2012, 1),   # essential

    # Additional irrelevant depreciation figures
    ("depreciation", 2015, 2014, 3),
    ("depreciation", 2012, 2011, 4),

    # Other metrics for noise
    ("revenue", 2014, 2013, 12),
    ("revenue", 2013, 2012, 8),
    ("revenue", 2012, 2011, 5),

    ("operating_expenses", 2014, 2013, -2),
    ("operating_expenses", 2013, 2012, 1),

    ("net_income", 2014, 2013, 9),
    ("net_income", 2013, 2012, 6),
]

# Expense categories purely for realism – not used in any plan.
EXPENSE_CATEGORIES = ["fuel", "taxes", "maintenance", "salaries", "rent"]


def create_database(db_path: str):
    """(Re)create the SQLite database at *db_path* with the augmented schema."""

    # Remove existing DB so reruns are idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key enforcement.
    cur.execute("PRAGMA foreign_keys = ON;")

    # --- Schema ----------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE year_over_year_changes (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id          INTEGER NOT NULL,
            year_id            INTEGER NOT NULL,
            compare_to_year_id INTEGER NOT NULL,
            percent_change     INTEGER NOT NULL,
            FOREIGN KEY (metric_id)          REFERENCES metrics(id),
            FOREIGN KEY (year_id)            REFERENCES years(id),
            FOREIGN KEY (compare_to_year_id) REFERENCES years(id)
        );

        CREATE TABLE expense_breakdown (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL,
            category    TEXT NOT NULL,
            amount_musd REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # --- Populate years & metrics ---------------------------------------------
    cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in YEARS])
    cur.executemany("INSERT INTO metrics (name) VALUES (?);", [(m,) for m in METRICS])

    # Helper maps to translate year / metric names to IDs.
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}
    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # --- Populate year_over_year_changes --------------------------------------
    yoy_rows = [
        (
            metric_id_map[metric],
            year_id_map[year],
            year_id_map[compare_to_year],
            pct,
        )
        for metric, year, compare_to_year, pct in YOY_CHANGES
    ]

    cur.executemany(
        """
        INSERT INTO year_over_year_changes (metric_id, year_id, compare_to_year_id, percent_change)
        VALUES (?, ?, ?, ?);
        """,
        yoy_rows,
    )

    # --- Populate expense_breakdown with synthetic noise ----------------------
    for year in YEARS:
        for cat in EXPENSE_CATEGORIES:
            # Just some made-up deterministic amount: amount = (year % 10) * len(cat)
            amount = ((year % 10) * len(cat)) + 100  # keep values > 100 for variety
            cur.execute(
                """
                INSERT INTO expense_breakdown (year_id, category, amount_musd)
                VALUES (?, ?, ?);
                """,
                (year_id_map[year], cat, float(amount)),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
