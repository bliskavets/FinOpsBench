import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the initial version by introducing
multiple related tables and a larger set of rows – some relevant, some
purely distractive – so that the reasoning path to the benchmark answer is
longer and therefore harder for an agentic solver.

The schema intentionally normalises the data that, in the simpler database,
was stored in a single wide table.  An agent now has to perform implicit
joins (encapsulated by tools) or multiple queries to reconstruct the needed
figures.

Schema
------
1. plan_types
       id           INTEGER PRIMARY KEY
       plan_name    TEXT UNIQUE NOT NULL          -- e.g., "Savings Plan"

2. contribution_categories
       id           INTEGER PRIMARY KEY
       category_name TEXT UNIQUE NOT NULL         -- e.g., "Discretionary Company Contribution"

3. plan_financials
       year         INTEGER NOT NULL              -- fiscal year
       plan_type_id INTEGER NOT NULL              -- FK → plan_types(id)
       category_id  INTEGER NOT NULL              -- FK → contribution_categories(id)
       country      TEXT NOT NULL                 -- "domestic" / "foreign" / etc.
       amount       REAL  NOT NULL
       PRIMARY KEY (year, plan_type_id, category_id, country)

Only a subset of the rows inserted are actually required to compute the
answer (2018 domestic Savings Plan discretionary contribution / participant
forfeitures).  Additional rows constitute noise.
"""

# ---------------------------------------------------------------------------
# Static reference data
# ---------------------------------------------------------------------------

PLAN_TYPES = [
    (1, "Savings Plan"),
    (2, "Pension Plan"),
    (3, "Post-retirement Benefit Plan"),
]

CONTRIBUTION_CATEGORIES = [
    (1, "Discretionary Company Contribution"),
    (2, "Participant Forfeitures"),
    (3, "Total Expense"),
    (4, "Benefit Payments"),  # noise – not required for the benchmark
]

# (year, plan_type_id, category_id, country, amount)
PLAN_FINANCIAL_ROWS = [
    # --------------------  DATA **REQUIRED** FOR THE ANSWER  -----------------
    # Domestic Savings Plan – Discretionary contributions & forfeitures
    (2016, 1, 1, "domestic", 6.1),
    (2016, 1, 2, "domestic", 4.4),
    (2017, 1, 1, "domestic", 3.6),
    (2017, 1, 2, "domestic", 4.6),
    (2018, 1, 1, "domestic", 6.7),
    (2018, 1, 2, "domestic", 5.8),
    (2019, 1, 1, "domestic", 7.0),  # extra year – not needed but increases clutter
    (2019, 1, 2, "domestic", 5.9),

    # Total expense rows (also noise for the benchmark question)
    (2016, 1, 3, "domestic", 47.0),
    (2017, 1, 3, "domestic", 47.2),
    (2018, 1, 3, "domestic", 52.6),
    (2019, 1, 3, "domestic", 55.0),

    # --------------------           DISTRACTION DATA          -----------------
    # Foreign Savings Plan
    (2016, 1, 1, "foreign", 5.0),
    (2016, 1, 2, "foreign", 3.0),
    (2017, 1, 1, "foreign", 4.8),
    (2017, 1, 2, "foreign", 3.1),
    (2018, 1, 1, "foreign", 5.2),
    (2018, 1, 2, "foreign", 3.3),

    # Pension Plan – irrelevant to the benchmark
    (2018, 2, 4, "domestic", 14.5),
    (2019, 2, 4, "domestic", 8.8),
    (2020, 2, 4, "domestic", 8.0),
]


# ---------------------------------------------------------------------------
# Generator utility
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path) -> None:
    """Create and populate the augmented SQLite database at *db_path*."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop tables if they already exist to keep the generator idempotent
        cur.executescript(
            """
            DROP TABLE IF EXISTS plan_financials;
            DROP TABLE IF EXISTS plan_types;
            DROP TABLE IF EXISTS contribution_categories;
            """
        )

        # Create dimension tables
        cur.execute(
            """
            CREATE TABLE plan_types (
                id         INTEGER PRIMARY KEY,
                plan_name  TEXT UNIQUE NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE contribution_categories (
                id            INTEGER PRIMARY KEY,
                category_name TEXT UNIQUE NOT NULL
            );
            """
        )

        # Fact table
        cur.execute(
            """
            CREATE TABLE plan_financials (
                year         INTEGER NOT NULL,
                plan_type_id INTEGER NOT NULL,
                category_id  INTEGER NOT NULL,
                country      TEXT NOT NULL,
                amount       REAL NOT NULL,
                PRIMARY KEY (year, plan_type_id, category_id, country),
                FOREIGN KEY (plan_type_id)  REFERENCES plan_types(id),
                FOREIGN KEY (category_id)   REFERENCES contribution_categories(id)
            );
            """
        )

        # Insert static dictionary data
        cur.executemany(
            "INSERT INTO plan_types (id, plan_name) VALUES (?, ?);",
            PLAN_TYPES,
        )
        cur.executemany(
            "INSERT INTO contribution_categories (id, category_name) VALUES (?, ?);",
            CONTRIBUTION_CATEGORIES,
        )

        # Populate fact rows
        cur.executemany(
            """
            INSERT INTO plan_financials
                (year, plan_type_id, category_id, country, amount)
            VALUES (?, ?, ?, ?, ?);
            """,
            PLAN_FINANCIAL_ROWS,
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB for the benchmark.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(Path(args.output))
