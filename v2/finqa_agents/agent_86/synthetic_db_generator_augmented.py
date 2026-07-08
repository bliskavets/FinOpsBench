import argparse
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This augmented generator builds a *richer* synthetic finance database that
contains several related tables and multiple fiscal years, plan categories and
metrics.  Only a *subset* of that information is required to solve the sample
question, but the extra structure/rows make the environment more challenging
for tool-using agents (spurious paths, misleading data, etc.).

Schema (overview)
=================
1. fiscal_years(year INTEGER PRIMARY KEY, description TEXT)
2. plan_categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE, approved BOOLEAN)
3. equity_plan_metrics(
       id INTEGER PRIMARY KEY,
       fiscal_year INTEGER   REFERENCES fiscal_years(year),
       plan_category_id INTEGER REFERENCES plan_categories(id),
       metric_name TEXT,                       -- e.g. 'to_be_issued'
       metric_value REAL
   )

Only three metrics are *guaranteed* for every (year, category) pair that the
SEC table discloses:  "to_be_issued", "remaining_available", and
"weighted_avg_price".  Additional metrics (e.g. "shares_canceled") are added
for noise.

The pivotal figures for year 2006 and category "total" match the original
problem statement exactly so the correct answer remains discoverable.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables to make the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS equity_plan_metrics;
        DROP TABLE IF EXISTS plan_categories;
        DROP TABLE IF EXISTS fiscal_years;
        """
    )

    # Core dimension tables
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
        CREATE TABLE plan_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            approved BOOLEAN NOT NULL CHECK (approved IN (0,1))
        );
        """
    )

    # Fact table with a key-value metric layout
    cur.execute(
        """
        CREATE TABLE equity_plan_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL REFERENCES fiscal_years(year),
            plan_category_id INTEGER NOT NULL REFERENCES plan_categories(id),
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            UNIQUE(fiscal_year, plan_category_id, metric_name)
        );
        """
    )

    conn.commit()


def seed_reference_data(conn: sqlite3.Connection) -> Tuple[int, int, int]:
    """Insert rows for fiscal years and plan categories.

    Returns
    -------
    Tuple[int, int, int]
        The plan_category_id values for ('approved', 'not_approved', 'total').
    """
    cur = conn.cursor()

    # Fiscal years 2004-2008 (noise + target 2006)
    fiscal_year_rows = [
        (year, f"Synthetic disclosure for fiscal year {year}") for year in range(2004, 2009)
    ]
    cur.executemany("INSERT INTO fiscal_years (year, description) VALUES (?, ?);", fiscal_year_rows)

    # Plan categories — a superset of what is needed
    categories: List[Tuple[str, bool]] = [
        ("approved", True),
        ("not_approved", False),
        ("total", False),
        ("legacy", True),          # irrelevant noise
        ("executive_only", True)   # irrelevant noise
    ]
    cur.executemany(
        "INSERT INTO plan_categories (name, approved) VALUES (?, ?);",
        categories,
    )

    # Retrieve IDs for convenient later use
    cur.execute("SELECT id, name FROM plan_categories;")
    lookup = {name: cid for cid, name in cur.fetchall()}

    conn.commit()
    return lookup["approved"], lookup["not_approved"], lookup["total"]


def _insert_metric(cur: sqlite3.Cursor, year: int, cat_id: int, name: str, value):
    cur.execute(
        """
        INSERT OR REPLACE INTO equity_plan_metrics
            (fiscal_year, plan_category_id, metric_name, metric_value)
        VALUES (?, ?, ?, ?);
        """,
        (year, cat_id, name, value),
    )


def seed_metrics(conn: sqlite3.Connection, approved_id: int, not_app_id: int, total_id: int):
    """Populate the equity_plan_metrics table with both real and synthetic data."""
    cur = conn.cursor()

    # Helper to synthesize random but plausible numbers for noise years
    def random_int(low: int, high: int) -> int:
        return random.randint(low, high)

    # Years 2004-2008 (inclusive)
    for year in range(2004, 2009):
        # Generate noisy numbers for categories and metrics
        for cat_id in [approved_id, not_app_id, total_id]:
            # Skip 2006 for now — we'll insert authoritative numbers later
            if year == 2006 and cat_id in (approved_id, not_app_id, total_id):
                continue

            to_be_issued = random_int(1_000, 6_000_000)
            remaining_available = random_int(1_000, 6_000_000)
            weighted_avg_price = round(random.uniform(10, 100), 2)

            _insert_metric(cur, year, cat_id, "to_be_issued", to_be_issued)
            _insert_metric(cur, year, cat_id, "remaining_available", remaining_available)
            _insert_metric(cur, year, cat_id, "weighted_avg_price", weighted_avg_price)
            # Add extra noisy metric
            _insert_metric(cur, year, cat_id, "shares_canceled", random_int(0, 50_000))

    # Insert the *true* 2006 figures from the disclosure
    disclosure_2006 = {
        approved_id: {
            "to_be_issued": 4_852_978,
            "remaining_available": 5_941_210,
            "weighted_avg_price": 26.69,
        },
        not_app_id: {
            "to_be_issued": 2_013,
            "remaining_available": 2_013,
            "weighted_avg_price": 20.13,  # Made-up (original table used value 2013 but that's nonsensical as $)
        },
        total_id: {
            "to_be_issued": 4_852_978,
            "remaining_available": 5_941_210,
            "weighted_avg_price": 26.69,
        },
    }

    for cat_id, metrics in disclosure_2006.items():
        for metric_name, metric_value in metrics.items():
            _insert_metric(cur, 2006, cat_id, metric_name, metric_value)
        # also add noise metric for consistency
        _insert_metric(cur, 2006, cat_id, "shares_canceled", random_int(0, 50_000))

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        approved_id, not_app_id, total_id = seed_reference_data(conn)
        seed_metrics(conn, approved_id, not_app_id, total_id)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
