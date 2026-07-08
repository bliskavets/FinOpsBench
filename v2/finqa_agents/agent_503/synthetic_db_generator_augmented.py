"""
synthetic_db_generator_augmented.py

Builds a *richer* SQLite database that represents contractual obligations and
lots of surrounding, but irrelevant, financial data.  The goal is to keep the
(correct) path to the answer intact while adding additional structure and
potential distractions that will require more hops – and therefore better
reasoning – from an autonomous agent.

Schema overview
---------------
1. obligation_categories
   -------------------------------------------------------------
   category_id   INTEGER  PRIMARY KEY AUTOINCREMENT
   category_name TEXT     UNIQUE              -- e.g. "noncancelable operating leases"
   category_type TEXT                        -- e.g. "contractual", "operational"

2. obligation_yearly_breakdown
   -------------------------------------------------------------
   id           INTEGER  PRIMARY KEY AUTOINCREMENT
   category_id  INTEGER  FOREIGN KEY -> obligation_categories(category_id)
   period       TEXT                   -- e.g. "2012", "2013-14", "later"
   amount       REAL                   -- amounts in millions

3. obligation_totals  (pre–aggregated, convenience)
   -------------------------------------------------------------
   category_id  INTEGER  FOREIGN KEY -> obligation_categories(category_id)
   total_amount REAL

4. contractual_rollups
   -------------------------------------------------------------
   rollup_id    INTEGER  PRIMARY KEY AUTOINCREMENT
   rollup_name  TEXT     UNIQUE          -- for now only "total_contractual_obligations"
   total_amount REAL

5. dummy_operating_expenses  (noise)
   -------------------------------------------------------------
   expense_id   INTEGER  PRIMARY KEY AUTOINCREMENT
   expense_name TEXT
   projected_2012 REAL
   projected_2013 REAL
   projected_2014 REAL

Only the first four tables are needed to answer the question, but the extra
one plus dozens of irrelevant rows are added to make naïve approaches more
likely to take wrong turns.
"""

import argparse
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Core contractual-obligation data (taken from the scenario) -----------------
# ---------------------------------------------------------------------------

# (category_name, category_type, yearly_breakdown)
# yearly_breakdown = List[Tuple[period, amount]]
CONTRACTUAL_CATEGORIES: List[Tuple[str, str, List[Tuple[str, float]]]] = [
    (
        "noncancelable operating leases",
        "contractual",
        [
            ("2012", 31.0),
            ("2013-14", 63.0),
            ("2015-16", 57.0),
            ("later", 34.0),
        ],
    ),
    (
        "other purchase commitments",
        "contractual",
        [
            ("2012", 112.0),
            ("2013-14", 38.0),
            ("2015-16", 10.0),
        ],
    ),
]

# Additional categories that are *not* part of contractual obligations – pure
# noise to mislead the agent if it simply enumerates everything.
NON_CONTRACTUAL_CATEGORIES = [
    (
        "capital expenditures",
        "planned",
        [("2012", 75.0), ("2013", 80.0), ("2014", 85.0)],
    ),
    (
        "marketing spend commitments",
        "operational",
        [("2012", 20.0), ("2013", 22.0), ("2014", 24.0)],
    ),
]

# How many *extra* bogus categories (with random numbers) we want to sprinkle
# into the DB.  These rows provide additional distraction but are excluded from
# the contractual roll-up.
NUM_RANDOM_NOISE_CATEGORIES = 30

random.seed(42)  # reproducibility


def _generate_noise_categories(n: int) -> List[Tuple[str, str, List[Tuple[str, float]]]]:
    """Create `n` random categories that look legitimate but are irrelevant."""
    categories = []
    for i in range(n):
        cat_name = f"miscellaneous expense line #{i + 1}"
        cat_type = random.choice(["operational", "planned", "marketing"])
        breakdown = []
        # generate 1-5 periods of random data between 1 and 150
        for _ in range(random.randint(1, 5)):
            period = random.choice([
                "2012",
                "2013",
                "2014",
                "2015",
                "2016",
                "later",
                "2013-14",
            ])
            amount = round(random.uniform(1.0, 150.0), 2)
            breakdown.append((period, amount))
        categories.append((cat_name, cat_type, breakdown))
    return categories


# Combine everything.
ALL_CATEGORIES = (
    CONTRACTUAL_CATEGORIES
    + NON_CONTRACTUAL_CATEGORIES
    + _generate_noise_categories(NUM_RANDOM_NOISE_CATEGORIES)
)


# ---------------------------------------------------------------------------
# DB-build helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Obliteration – make idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS obligation_yearly_breakdown;
        DROP TABLE IF EXISTS obligation_totals;
        DROP TABLE IF EXISTS contractual_rollups;
        DROP TABLE IF EXISTS obligation_categories;
        DROP TABLE IF EXISTS dummy_operating_expenses;
        """
    )

    cur.executescript(
        """
        CREATE TABLE obligation_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT    UNIQUE,
            category_type TEXT
        );

        CREATE TABLE obligation_yearly_breakdown (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER,
            period      TEXT,
            amount      REAL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        );

        CREATE TABLE obligation_totals (
            category_id  INTEGER,
            total_amount REAL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        );

        CREATE TABLE contractual_rollups (
            rollup_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            rollup_name  TEXT UNIQUE,
            total_amount REAL
        );

        -- Completely irrelevant table: extra distraction
        CREATE TABLE dummy_operating_expenses (
            expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_name TEXT,
            projected_2012 REAL,
            projected_2013 REAL,
            projected_2014 REAL
        );
        """
    )

    conn.commit()


def _insert_obligation_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # First insert categories and keep a mapping from name -> id
    name_to_id = {}
    for cat_name, cat_type, _ in ALL_CATEGORIES:
        cur.execute(
            "INSERT INTO obligation_categories (category_name, category_type) VALUES (?, ?)",
            (cat_name, cat_type),
        )
        name_to_id[cat_name] = cur.lastrowid

    # Insert yearly breakdown + accumulate totals per category.
    totals_accumulator = {name: 0.0 for name, _, _ in ALL_CATEGORIES}
    breakdown_rows = []
    for cat_name, _, breakdown in ALL_CATEGORIES:
        c_id = name_to_id[cat_name]
        for period, amount in breakdown:
            breakdown_rows.append((c_id, period, amount))
            totals_accumulator[cat_name] += amount
    cur.executemany(
        "INSERT INTO obligation_yearly_breakdown (category_id, period, amount) VALUES (?, ?, ?)",
        breakdown_rows,
    )

    # Insert totals table
    totals_rows = [
        (name_to_id[cat_name], round(total_amt, 2))
        for cat_name, total_amt in totals_accumulator.items()
    ]
    cur.executemany(
        "INSERT INTO obligation_totals (category_id, total_amount) VALUES (?, ?)",
        totals_rows,
    )

    # Compute contractual roll-up (only categories whose *stored* type == "contractual")
    cur.execute(
        """
        SELECT SUM(total_amount)
          FROM obligation_totals ot
          JOIN obligation_categories oc ON oc.category_id = ot.category_id
         WHERE oc.category_type = 'contractual'
        """
    )
    (contractual_total,) = cur.fetchone()
    cur.execute(
        "INSERT INTO contractual_rollups (rollup_name, total_amount) VALUES (?, ?)",
        ("total_contractual_obligations", contractual_total),
    )

    conn.commit()


def _insert_dummy_expenses(conn: sqlite3.Connection):
    """Populate the dummy_operating_expenses table with irrelevant data."""
    cur = conn.cursor()
    dummy_rows = []
    for i in range(50):
        name = f"overhead cost #{i + 1}"
        r2012 = round(random.uniform(5.0, 50.0), 2)
        r2013 = round(random.uniform(5.0, 50.0), 2)
        r2014 = round(random.uniform(5.0, 50.0), 2)
        dummy_rows.append((name, r2012, r2013, r2014))
    cur.executemany(
        "INSERT INTO dummy_operating_expenses (expense_name, projected_2012, projected_2013, projected_2014) VALUES (?, ?, ?, ?)",
        dummy_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Script entry-point ---------------------------------------------------------
# ---------------------------------------------------------------------------

def create_db(path: str = "synthetic_finance.db"):
    conn = sqlite3.connect(path)
    try:
        _init_schema(conn)
        _insert_obligation_data(conn)
        _insert_dummy_expenses(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic DB successfully created at {args.output}")


if __name__ == "__main__":
    main()
