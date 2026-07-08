import argparse
import sqlite3
import random
from pathlib import Path

"""Synthetic DB generator (augmented version).

The goal of this augmented generator is to embed the three depreciation figures
(405, 392, 374 for 2015-2013) inside a richer multi-table schema so that an
agent has to perform several hops (segment filtering ➜ category filtering ➜ year
aggregation) in order to recover them.  Additional noise (extra divisions,
expense categories and fiscal years) is included to increase the search space
without breaking referential integrity.
"""

# -----------------------------------------------------------------------------
# Schema helpers
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Divisional structure — the company reports by operating division.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS divisions (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            active      INTEGER DEFAULT 1    -- 1 = still operating, 0 = discontinued
        );
        """
    )

    # A lookup for recognised expense categories (Depreciation, Maintenance …).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        );
        """
    )

    # The main fact table with one row per (division, category, year).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            division_id     INTEGER,
            category_id     INTEGER,
            fiscal_year     INTEGER,
            amount          INTEGER,   -- in millions USD for simplicity
            PRIMARY KEY (division_id, category_id, fiscal_year),
            FOREIGN KEY (division_id)  REFERENCES divisions(id),
            FOREIGN KEY (category_id)  REFERENCES expense_categories(id)
        );
        """
    )

    # OPTIONAL: a summary table that *could* mislead an agent if relied upon —
    # we purposely exclude totals for the target years to enforce multi-hop.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS division_year_summaries (
            division_id INTEGER,
            fiscal_year INTEGER,
            total_expenses INTEGER,      -- sum of *all* categories for the year
            PRIMARY KEY (division_id, fiscal_year),
            FOREIGN KEY (division_id) REFERENCES divisions(id)
        );
        """
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Seed helpers
# -----------------------------------------------------------------------------


DIVISIONS = [
    (1, "Water Services", 1),
    (2, "Electric Services", 1),
    (3, "Corporate & Other", 1),
    # Noise division that is inactive and irrelevant
    (4, "Discontinued Manufacturing", 0),
]

EXPENSE_CATEGORIES = [
    (1, "Depreciation"),
    (2, "Maintenance"),
    (3, "Interest Expense"),
    (4, "Research & Development"),
]

TARGET_DEPRECIATION = {
    # year: (Water, Electric, Corporate)
    2013: (150, 200, 24),   # totals 374
    2014: (160, 210, 22),   # totals 392
    2015: (165, 220, 20),   # totals 405
}

NOISE_YEARS_BEFORE = [2011, 2012]
NOISE_YEARS_AFTER = [2016]
ALL_YEARS = NOISE_YEARS_BEFORE + list(TARGET_DEPRECIATION.keys()) + NOISE_YEARS_AFTER


def seed_divisions_and_categories(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO divisions(id, name, active) VALUES (?, ?, ?);", DIVISIONS)
    cur.executemany("INSERT OR REPLACE INTO expense_categories(id, name) VALUES (?, ?);", EXPENSE_CATEGORIES)
    conn.commit()


def random_noise_amount():
    """Return a pseudo-realistic random expense amount."""
    return random.randint(10, 300)


def seed_expenses(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert depreciation figures for the target years (three core divisions).
    for year, (water_amt, electric_amt, corp_amt) in TARGET_DEPRECIATION.items():
        cur.executemany(
            "INSERT INTO expenses(division_id, category_id, fiscal_year, amount) VALUES (?, 1, ?, ?);",
            [
                (1, year, water_amt),
                (2, year, electric_amt),
                (3, year, corp_amt),
            ],
        )

    # Insert noise data for every combination of division/category/year not
    # already populated.  This significantly enlarges the table and makes the
    # direct path less obvious.
    for year in ALL_YEARS:
        for div_id, *_ in DIVISIONS:
            for cat_id, *_ in EXPENSE_CATEGORIES:
                key = (div_id, cat_id, year)
                # If the (division, Depreciation, year) row already exists and
                # should remain untouched, skip it.  Same for any row we might
                # have explicitly inserted above.
                cur.execute(
                    "SELECT 1 FROM expenses WHERE division_id=? AND category_id=? AND fiscal_year=?;",
                    key,
                )
                if cur.fetchone():
                    continue  # row exists

                # Otherwise, insert a random noise amount.
                cur.execute(
                    "INSERT INTO expenses(division_id, category_id, fiscal_year, amount) VALUES (?, ?, ?, ?);",
                    (div_id, cat_id, year, random_noise_amount()),
                )

    conn.commit()


def build_database(db_path: Path):
    # Fresh start each time
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_divisions_and_categories(conn)
        seed_expenses(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for multi-hop reasoning.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
