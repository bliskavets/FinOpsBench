import argparse
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py  (Step 5)
# -----------------------------------------------------------------------------
# A more elaborate financial-scenario database.  The information necessary to
# answer the target question is *still* present, but it now lives in a schema
# that requires at least two hops to retrieve:
#     • facility_categories          – id ⇢ human-readable name
#     • facility_metrics             – metric_name / metric_value per category
#
# We also introduce additional (distractor) categories and metrics so that an
# LLM must rely on the tools rather than brute-force scanning the DB.
# -----------------------------------------------------------------------------

# Core rows that are required for the benchmark --------------------------------------------------
essential_categories: List[Tuple[int, str]] = [
    (1, "switching centers"),
    (2, "data centers"),
    (3, "call center"),
    (4, "warehouses"),
]

# Additional distractor categories ---------------------------------------------------------------
extra_categories: List[Tuple[int, str]] = [
    (5, "retail stores"),
    (6, "office space"),
    (7, "macro towers"),
]

all_categories = essential_categories + extra_categories

# Metrics  (metric_name ➔ metric_value) -----------------------------------------------------------
# For each category we add two metrics

def metric_rows() -> List[Tuple[int, str, int]]:
    rows: List[Tuple[int, str, int]] = []

    # Ground-truth numbers (needed for the answer)
    rows.extend([
        #  id,               metric_name,              value
        (1, "approximate_size_sqft", 1_300_000),  # switching centers
        (1, "approximate_number",    61),
        (4, "approximate_size_sqft",   500_000),  # warehouses
        (4, "approximate_number",      21),
    ])

    # Correct but *irrelevant* data for the remaining essential categories
    rows.extend([
        (2, "approximate_size_sqft", 500_000),
        (2, "approximate_number",     6),
        (3, "approximate_size_sqft", 1_300_000),
        (3, "approximate_number",       17),
    ])

    # Distractor / noisy metrics for extra categories
    import random
    for cat_id, _ in extra_categories:
        rows.append((cat_id, "approximate_size_sqft", random.randint(50_000, 2_000_000)))
        rows.append((cat_id, "approximate_number", random.randint(5, 500)))

        # Add an additional *useless* metric to trip up naive agents
        rows.append((cat_id, "maintenance_cost_usd", random.randint(1_000_000, 50_000_000)))

    return rows


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop pre-existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS facility_metrics;
        DROP TABLE IF EXISTS facility_categories;
        """
    )

    # ──────────────────────────────────────────────────────────────────────
    # Schema
    # ──────────────────────────────────────────────────────────────────────
    cur.execute(
        """
        CREATE TABLE facility_categories (
            category_id   INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_metrics (
            category_id   INTEGER,
            metric_name   TEXT,
            metric_value  INTEGER,
            FOREIGN KEY(category_id) REFERENCES facility_categories(category_id),
            UNIQUE(category_id, metric_name)
        );
        """
    )

    # Insert categories & metrics
    cur.executemany(
        "INSERT INTO facility_categories VALUES (?, ?);",
        all_categories,
    )
    cur.executemany(
        "INSERT INTO facility_metrics VALUES (?, ?, ?);",
        metric_rows(),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path of the sqlite DB to generate"
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()