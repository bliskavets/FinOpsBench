import argparse
import sqlite3
import random

# ---------------------------------------------------------------------------
# Augmented Synthetic DB Generator
# ---------------------------------------------------------------------------
# This generator produces a *richer* finance database than the minimal version
# from step-2.  The purpose of the augmentation is to create potential
# distractors and make the reasoning path longer for an agent.
#
# SCHEMA (star-like dimensional model)
# ------------------------------
#   dim_year (
#       id      INTEGER PRIMARY KEY,
#       year    INTEGER UNIQUE
#   )
#
#   dim_category (
#       id          INTEGER PRIMARY KEY,
#       name        TEXT UNIQUE,          -- e.g. "legal expense"
#       group_name  TEXT                  -- e.g. "noninterest"
#   )
#
#   fact_expense (
#       year_id       INTEGER,
#       category_id   INTEGER,
#       amount_mil    REAL,
#       PRIMARY KEY (year_id, category_id),
#       FOREIGN KEY(year_id)     REFERENCES dim_year(id),
#       FOREIGN KEY(category_id) REFERENCES dim_category(id)
#   )
# ---------------------------------------------------------------------------
# We intentionally add many categories & years that are *not* needed for the
# answer, plus at least one fiscal year (2016) that lacks either FDIC or Legal
# expense to tempt an unwary agent into a trap.
# ---------------------------------------------------------------------------


YEARS = [2012, 2013, 2014, 2015, 2016]

CATEGORIES = [
    ("legal expense", "noninterest"),
    ("fdic expense", "noninterest"),
    ("compensation expense", "interest"),
    ("technology expense", "noninterest"),
    ("marketing expense", "noninterest"),
    ("occupancy expense", "noninterest"),
    ("litigation reserve", "noninterest"),
]

# Core figures required to answer the question (in millions)
ESSENTIAL_FACTS = {
    # (year, category) -> amount
    (2013, "legal expense"): 11143,
    (2013, "fdic expense"): 1496,
    (2014, "legal expense"): 2883,
    (2014, "fdic expense"): 1037,
    (2015, "legal expense"): 2969,
    (2015, "fdic expense"): 1227,
}


def random_amount(low: int = 100, high: int = 8000):
    """Return a random integer in [low, high] to populate distractor rows."""
    return random.randint(low, high)


def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure idempotency
    cur.execute("DROP TABLE IF EXISTS fact_expense;")
    cur.execute("DROP TABLE IF EXISTS dim_year;")
    cur.execute("DROP TABLE IF EXISTS dim_category;")

    # Create dimension tables
    cur.execute(
        """
        CREATE TABLE dim_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dim_category (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE,
            group_name TEXT
        );
        """
    )

    # Populate dimensions
    for yr in YEARS:
        cur.execute("INSERT INTO dim_year (year) VALUES (?);", (yr,))

    for name, group in CATEGORIES:
        cur.execute("INSERT INTO dim_category (name, group_name) VALUES (?, ?);", (name, group))

    # Helper dicts for id look-ups
    cur.execute("SELECT id, year FROM dim_year;")
    year_id_map = {year: _id for _id, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM dim_category;")
    cat_id_map = {name: _id for _id, name in cur.fetchall()}

    # Create fact table
    cur.execute(
        """
        CREATE TABLE fact_expense (
            year_id     INTEGER,
            category_id INTEGER,
            amount_mil  REAL,
            PRIMARY KEY (year_id, category_id),
            FOREIGN KEY(year_id)     REFERENCES dim_year(id),
            FOREIGN KEY(category_id) REFERENCES dim_category(id)
        );
        """
    )

    # Populate essential rows
    for (yr, cat), amt in ESSENTIAL_FACTS.items():
        cur.execute(
            "INSERT INTO fact_expense (year_id, category_id, amount_mil) VALUES (?, ?, ?);",
            (year_id_map[yr], cat_id_map[cat], amt),
        )

    # Populate distractor rows (random amounts)
    for yr in YEARS:
        for cat, _ in CATEGORIES:
            key = (yr, cat)
            if key in ESSENTIAL_FACTS:
                continue  # already inserted
            # Intentionally skip inserting Legal and FDIC for 2016 to create a trap
            if yr == 2016 and cat in {"legal expense", "fdic expense"}:
                continue
            cur.execute(
                "INSERT INTO fact_expense (year_id, category_id, amount_mil) VALUES (?, ?, ?);",
                (year_id_map[yr], cat_id_map[cat], random_amount()),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
