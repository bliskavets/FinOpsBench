import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

This script builds a *richer* sqlite database than the minimal version used
in the first part of the environment.  The intention is to introduce extra
schema layers, additional (distracting) data and therefore longer reasoning
paths, while still keeping the information required to answer the target
question (percent change in collateral between 2008 and 2009) intact.

Schema Overview (Augmented)
===========================
1. years
   ---------
   year_id   INTEGER  PRIMARY KEY AUTOINCREMENT
   year      INTEGER  UNIQUE NOT NULL

2. collateral_categories
   ----------------------
   category_id         INTEGER PRIMARY KEY AUTOINCREMENT
   name                TEXT    UNIQUE NOT NULL
   is_primary_target   INTEGER DEFAULT 0      -- 1 for the category we care about

3. collateral_values
   ------------------
   record_id    INTEGER PRIMARY KEY AUTOINCREMENT
   year_id      INTEGER  NOT NULL REFERENCES years(year_id)
   category_id  INTEGER  NOT NULL REFERENCES collateral_categories(category_id)
   amount       REAL     NOT NULL               -- numerical amount
   unit         TEXT     NOT NULL               -- "billion" / "million"
   currency     TEXT     NOT NULL DEFAULT 'USD'

The *primary* category that contains the figures we need is
"indemnified securities on loan".  For this category, we insert the exact
amount taken from the scenario (375.92 for 2009 and 333.07 for 2008) in the
unit "billion".  We deliberately add several more categories, years and
records – some using the unit "million" instead – to provide noise and create
potential pitfalls for an agent.
"""

PRIMARY_CATEGORY = "indemnified securities on loan"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS collateral_values;
        DROP TABLE IF EXISTS collateral_categories;
        DROP TABLE IF EXISTS years;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE collateral_categories (
            category_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name               TEXT UNIQUE NOT NULL,
            is_primary_target  INTEGER DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE collateral_values (
            record_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            unit        TEXT    NOT NULL CHECK(unit IN ('billion','million')),
            currency    TEXT    NOT NULL DEFAULT 'USD',
            FOREIGN KEY(year_id)     REFERENCES years(year_id),
            FOREIGN KEY(category_id) REFERENCES collateral_categories(category_id)
        )
        """
    )

    conn.commit()


def seed_years(conn: sqlite3.Connection):
    """Insert a handful of years: 2007-2011 inclusive."""
    years = [(yr,) for yr in range(2007, 2012)]
    conn.executemany("INSERT INTO years (year) VALUES (?)", years)
    conn.commit()


def seed_categories(conn: sqlite3.Connection):
    """Insert the primary category plus several distractor categories."""
    categories = [
        (PRIMARY_CATEGORY, 1),  # Our target
        ("indemnified repurchase agreements", 0),
        ("unfunded commitments", 0),
        ("standby letters of credit", 0),
        ("asset purchase agreements", 0),
        ("off-balance synthetic exposure", 0),
    ]
    conn.executemany(
        "INSERT INTO collateral_categories (name, is_primary_target) VALUES (?, ?)",
        categories,
    )
    conn.commit()


def _year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT year_id FROM years WHERE year = ?", (year,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Year {year} not in table *years*.")
    return res[0]


def _category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute(
        "SELECT category_id FROM collateral_categories WHERE name = ?", (name,)
    )
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Category '{name}' not in table *collateral_categories*.")
    return res[0]


def seed_values(conn: sqlite3.Connection):
    """Populate collateral_values with both signal and distracting data."""
    data = []

    # --- True signal records (unit = billion) ---
    data.append((2008, PRIMARY_CATEGORY, 333.07, "billion"))
    data.append((2009, PRIMARY_CATEGORY, 375.92, "billion"))

    # --- Add noise: same category but other years ---
    data.extend(
        [
            (2007, PRIMARY_CATEGORY, 320.50, "billion"),
            (2010, PRIMARY_CATEGORY, 380.25, "billion"),
            (2011, PRIMARY_CATEGORY, 399.10, "billion"),
        ]
    )

    # --- Noise: other categories across years (mix of units) ---
    import random, itertools

    other_categories = [
        "indemnified repurchase agreements",
        "unfunded commitments",
        "standby letters of credit",
        "asset purchase agreements",
        "off-balance synthetic exposure",
    ]
    years = list(range(2007, 2012))

    random.seed(42)  # Determinism across runs
    for yr, cat in itertools.product(years, other_categories):
        amount = round(random.uniform(1_000, 10_000), 2)  # random millions or billions
        unit = random.choice(["million", "billion"])
        data.append((yr, cat, amount, unit))

    # --- Insert all rows ---
    rows = []
    for year, category, amount, unit in data:
        yid = _year_id(conn, year)
        cid = _category_id(conn, category)
        rows.append((yid, cid, amount, unit))

    conn.executemany(
        """
        INSERT INTO collateral_values (year_id, category_id, amount, unit)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple tables and noisy data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_years(conn)
        seed_categories(conn)
        seed_values(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
