import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator builds on top of the minimal database that
was created in the first version.  The purpose of the augmented version is to
introduce additional structure and a larger volume of data so that an agent
has to navigate a more complex schema in order to obtain the information that
is actually relevant for the target question.

Schema overview
===============
1. expense_items
   --------------
   item_id      INTEGER  PRIMARY KEY AUTOINCREMENT
   name         TEXT     UNIQUE NOT NULL           -- e.g. "defined benefit plan income"
   category     TEXT                              -- e.g. "pensions & benefits"

2. corporate_expense_values
   ------------------------
   item_id      INTEGER  NOT NULL REFERENCES expense_items(item_id)
   fiscal_year  INTEGER  NOT NULL
   value        REAL     NOT NULL                 -- in millions of USD
   PRIMARY KEY (item_id, fiscal_year)

3. categories (purely decorative table to add noise)
   -------------------------------------------------
   category     TEXT PRIMARY KEY
   description  TEXT

4. cash_flow (IRRELEVANT FOR THE QUESTION – distraction)
   ----------------------------------------------------
   line_item    TEXT
   fiscal_year  INTEGER
   value        REAL

Only (1) and (2) are required for answering the question, but the additional
tables serve to make the environment noisier and therefore harder for an
agent.
"""

DEFAULT_DB = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Hard-coded *truth* data for the key expense items involved in the question.
# ---------------------------------------------------------------------------
TRUTH_EXPENSE_DATA: List[Tuple[str, Dict[int, float], str]] = [
    #  (item name,                    {year: value},      category)
    (
        "defined benefit plan income",
        {2014: 4.8, 2015: 6.1, 2016: 2.9, 2017: 3.2, 2018: 3.0},
        "pensions & benefits",
    ),
    (
        "defined benefit plan recognition of actuarial losses",
        {2014: -3.0, 2015: -2.5, 2016: -1.9, 2017: -2.2, 2018: -2.0},
        "pensions & benefits",
    ),
    (
        "general and administrative expense",
        {2014: -68.5, 2015: -70.1, 2016: -80.9, 2017: -82.0, 2018: -83.4},
        "overhead",
    ),
    (
        "norcraft transaction costs",
        {2014: -15.1, 2015: -15.1, 2016: 0.0},
        "mergers & acquisitions",
    ),
    (
        "total corporate expenses",
        {2014: -86.6, 2015: -81.6, 2016: -79.9, 2017: -81.4, 2018: -82.4},
        "summary",
    ),
]

# ---------------------------------------------------------------------------
# Additional randomly generated noise data (distractor rows)
# ---------------------------------------------------------------------------
NOISE_ITEM_NAMES = [
    "marketing expense",
    "research and development",
    "interest expense",
    "share-based compensation",
    "depreciation and amortisation",
    "revenue – north america",
    "revenue – emea",
    "revenue – apac",
]

YEARS = list(range(2013, 2020))

random.seed(42)  # deterministic noise so that CI / unit tests are stable


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables of the augmented schema."""
    cur.executescript(
        """
        CREATE TABLE expense_items (
            item_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );

        CREATE TABLE corporate_expense_values (
            item_id      INTEGER NOT NULL REFERENCES expense_items(item_id),
            fiscal_year  INTEGER NOT NULL,
            value        REAL    NOT NULL,
            PRIMARY KEY (item_id, fiscal_year)
        );

        CREATE TABLE categories (
            category     TEXT PRIMARY KEY,
            description  TEXT
        );

        -- Entirely irrelevant table that exists solely to introduce noise.
        CREATE TABLE cash_flow (
            line_item    TEXT,
            fiscal_year  INTEGER,
            value        REAL
        );
        """
    )


def insert_core_expense_data(cur: sqlite3.Cursor) -> None:
    """Insert the hard-coded *truth* rows required to answer the question."""
    for item_name, year_values, category in TRUTH_EXPENSE_DATA:
        # Insert into expense_items and get the generated item_id
        cur.execute(
            "INSERT INTO expense_items (name, category) VALUES (?, ?);",
            (item_name.lower(), category),
        )
        item_id = cur.lastrowid

        # Insert the year-by-year numeric values
        values_to_insert = [
            (item_id, year, val) for year, val in year_values.items()
        ]
        cur.executemany(
            "INSERT INTO corporate_expense_values (item_id, fiscal_year, value) VALUES (?, ?, ?);",
            values_to_insert,
        )


def insert_noise(cur: sqlite3.Cursor) -> None:
    """Populate the database with random noise rows so that the environment
    becomes larger and less deterministic, increasing the likelihood that an
    agent will take sub-optimal paths when reasoning."""
    # 1. Categories (dummy descriptions)
    categories = {
        "overhead": "General corporate overhead and admin costs.",
        "pensions & benefits": "Expenses related to employee benefit schemes.",
        "mergers & acquisitions": "Costs incurred in the course of M&A activity.",
        "summary": "Pre-aggregated summary rows.",
        "sales & marketing": "Advertising, promotions, and related costs.",
        "rnd": "Research and development efforts.",
    }

    cur.executemany(
        "INSERT OR IGNORE INTO categories (category, description) VALUES (?, ?);",
        categories.items(),
    )

    # 2. Expense items that are *not* useful for the target question
    for noise_name in NOISE_ITEM_NAMES:
        category = random.choice(list(categories.keys()))
        cur.execute(
            "INSERT OR IGNORE INTO expense_items (name, category) VALUES (?, ?);",
            (noise_name.lower(), category),
        )
        item_id = cur.lastrowid
        # In very unlikely case of name clash (shouldn't happen), fetch id manually
        if item_id is None:
            item_id = cur.execute(
                "SELECT item_id FROM expense_items WHERE name = ?;", (noise_name.lower(),)
            ).fetchone()[0]

        # Insert random values for multiple fiscal years
        rows: List[Tuple[int, int, float]] = []
        for year in YEARS:
            # Generate a random value in a plausible financial range
            value = round(random.uniform(-120.0, 300.0), 1)
            rows.append((item_id, year, value))
        cur.executemany(
            "INSERT OR IGNORE INTO corporate_expense_values (item_id, fiscal_year, value) VALUES (?, ?, ?);",
            rows,
        )

    # 3. Populate cash_flow table with meaningless data (pure distraction)
    cash_flow_items = [
        "net cash from operating activities",
        "net cash used in investing activities",
        "net cash from financing activities",
    ]
    cash_rows: List[Tuple[str, int, float]] = []
    for line in cash_flow_items:
        for year in YEARS:
            value = round(random.uniform(-500.0, 800.0), 1)
            cash_rows.append((line, year, value))

    cur.executemany(
        "INSERT INTO cash_flow (line_item, fiscal_year, value) VALUES (?, ?, ?);",
        cash_rows,
    )


# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create (or recreate) the SQLite database at *db_path*."""
    if db_path.exists():
        db_path.unlink()  # Start from scratch for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_core_expense_data(cur)
    insert_noise(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance database that contains the data necessary to answer the question but is intentionally noisy and multi-table to make reasoning harder for LLM agents.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB,
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
