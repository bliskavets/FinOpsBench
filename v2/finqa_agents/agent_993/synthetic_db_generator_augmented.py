import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This script generates a richer, more relational synthetic finance database that
captures liability balances across multiple dimensions (year, category, metric).
The structure purposefully introduces additional tables and irrelevant data in
order to lengthen the reasoning chain for an agent.

Schema overview (SQLite):

1. years (id INTEGER PK, calendar_year INTEGER UNIQUE)
2. liability_categories (id INTEGER PK, name TEXT UNIQUE)
3. liability_metrics (id INTEGER PK, metric_name TEXT UNIQUE)
4. liability_amounts (
       id INTEGER PK,
       year_id INTEGER REFERENCES years(id),
       category_id INTEGER REFERENCES liability_categories(id),
       metric_id INTEGER REFERENCES liability_metrics(id),
       amount_millions REAL
   )

Only ONE specific row inside the liability_amounts table is required to answer
our target question:
    category: 'sales_return_rebate_discount'
    metric:   'end_of_year'
    years:    2017, 2018

All other data are distractors meant to complicate the environment.
"""

# ---------------------------------------------------------------------------
# Helper builders
# ---------------------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE
        );

        CREATE TABLE liability_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        CREATE TABLE liability_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE
        );

        CREATE TABLE liability_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (category_id) REFERENCES liability_categories(id),
            FOREIGN KEY (metric_id) REFERENCES liability_metrics(id)
        );
        """
    )


def populate_reference_data(cur: sqlite3.Cursor) -> Tuple[dict, dict, dict]:
    """Insert reference rows and return lookup dictionaries for IDs."""
    # Years we will include (extra years for noise)
    years: List[int] = [2015, 2016, 2017, 2018, 2019]
    cur.executemany("INSERT INTO years(calendar_year) VALUES (?);", [(y,) for y in years])

    # Liability categories – add irrelevant categories for distraction
    categories = [
        "sales_return_rebate_discount",  # The relevant one
        "product_litigation",
        "environmental",
        "goodwill_impairment",
    ]
    cur.executemany("INSERT INTO liability_categories(name) VALUES (?);", [(c,) for c in categories])

    # Metrics – provide beginning, end, payments, etc.
    metrics = [
        "beginning_of_year",
        "end_of_year",        # Relevant
        "payments",
        "reductions",
    ]
    cur.executemany("INSERT INTO liability_metrics(metric_name) VALUES (?);", [(m,) for m in metrics])

    # Build lookup dicts
    cur.execute("SELECT id, calendar_year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM liability_categories;")
    cat_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, metric_name FROM liability_metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    return year_id_map, cat_id_map, metric_id_map


def insert_distractor_amounts(cur: sqlite3.Cursor,
                              year_ids: dict,
                              cat_ids: dict,
                              metric_ids: dict) -> None:
    """Populate the database with irrelevant/random liability values."""
    rng = random.Random(42)

    records = []
    for year in year_ids.keys():
        for category in cat_ids.keys():
            for metric in metric_ids.keys():
                # Skip the actual relevant rows; they'll be inserted separately
                if category == "sales_return_rebate_discount" and metric == "end_of_year" and year in (2017, 2018):
                    continue
                # Generate a random amount between 100 and 15,000 (millions)
                amt = round(rng.uniform(100.0, 15000.0), 1)
                records.append(
                    (
                        year_ids[year],
                        cat_ids[category],
                        metric_ids[metric],
                        amt,
                    )
                )
    cur.executemany(
        """
        INSERT INTO liability_amounts (year_id, category_id, metric_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        records,
    )


def insert_relevant_amounts(cur: sqlite3.Cursor,
                            year_ids: dict,
                            cat_ids: dict,
                            metric_ids: dict) -> None:
    """Insert the two ground-truth liability balances required for the task."""
    data = [
        # (calendar_year, amount_in_millions)
        (2017, 4172.0),
        (2018, 4678.2),
    ]

    records = [
        (
            year_ids[yr],
            cat_ids["sales_return_rebate_discount"],
            metric_ids["end_of_year"],
            amt,
        )
        for yr, amt in data
    ]

    cur.executemany(
        """
        INSERT INTO liability_amounts (year_id, category_id, metric_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        records,
    )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str) -> None:
    # Remove existing DB so we always create from scratch
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Phase 1 – schema
    create_tables(cur)

    # Phase 2 – reference data insertion
    year_ids, cat_ids, metric_ids = populate_reference_data(cur)

    # Phase 3 – insert distractors first, then true data
    insert_distractor_amounts(cur, year_ids, cat_ids, metric_ids)
    insert_relevant_amounts(cur, year_ids, cat_ids, metric_ids)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for agent evaluation.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
