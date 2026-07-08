import argparse
import os
import sqlite3
import math
import random

# ---------------------------------------------------------------------------
# Synthetic data (amounts are in millions of U.S. dollars)
# ---------------------------------------------------------------------------
# Base data exactly mirrors the figures contained in the original scenario’s
# table (except that the grand‐total line is *not* included – we will derive it
# later so that it stays consistent with any synthetic splits we make).
BASE_DATA = {
    "commercial and similar letters of credit": {2018: 5461, 2017: 5000},
    "one- to four-family residential mortgages": {2018: 2671, 2017: 2674},
    "revolving open-end loans secured by one- to four-family residential properties": {2018: 11374, 2017: 12323},
    "commercial real estate construction and land development": {2018: 11293, 2017: 11151},
    "credit card lines": {2018: 696007, 2017: 678300},
    "commercial and other consumer loan commitments": {2018: 288767, 2017: 272655},
    "other commitments and contingencies": {2018: 3321, 2017: 3071},
}

# Some decoy / distracting categories that are irrelevant for the main task.
DECOY_DATA = {
    "reverse repurchase agreements": {2018: 36100, 2017: 35000},
    "securities lending agreements": {2018: 30700, 2017: 19100},
}

# Ratio that determines the US vs. outside-US split. We pick fixed deterministic
# pseudo-random values that add some variety but stay reproducible.
RANDOM_SEED = 42
US_RATIO_RANGE = (0.55, 0.85)  # between 55 % and 85 % of the total goes to US


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE regions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE commitment_categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE commitment_amounts (
            category_id INTEGER NOT NULL,
            region_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      INTEGER NOT NULL,   -- stored in *millions* of dollars
            
            FOREIGN KEY(category_id) REFERENCES commitment_categories(id),
            FOREIGN KEY(region_id)   REFERENCES regions(id),
            UNIQUE(category_id, region_id, year)
        );
        """
    )


def _insert_regions(cur: sqlite3.Cursor):
    regions = ["us", "outside_us", "combined"]
    cur.executemany("INSERT INTO regions (name) VALUES (?)", [(r,) for r in regions])


def _insert_categories(cur: sqlite3.Cursor, categories):
    cur.executemany(
        "INSERT INTO commitment_categories (name) VALUES (?)",
        [(c,) for c in categories],
    )


def _get_region_id(cur: sqlite3.Cursor, name: str) -> int:
    return cur.execute("SELECT id FROM regions WHERE name=?", (name,)).fetchone()[0]


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    return cur.execute("SELECT id FROM commitment_categories WHERE name=?", (name,)).fetchone()[0]


def _insert_amounts_for_category(cur: sqlite3.Cursor, cat_name: str, yearly_data: dict):
    """Split *yearly_data* into US / outside-US rows and insert them."""
    cat_id = _get_category_id(cur, cat_name)
    us_region = _get_region_id(cur, "us")
    exus_region = _get_region_id(cur, "outside_us")

    for year, total_amount in yearly_data.items():
        # Deterministic pseudo-random split ratio per (category, year)
        random.seed(f"{cat_name}-{year}-{RANDOM_SEED}")
        us_ratio = random.uniform(*US_RATIO_RANGE)
        us_amount = int(math.floor(total_amount * us_ratio))
        exus_amount = total_amount - us_amount  # rest goes outside US

        rows = [
            (cat_id, us_region, year, us_amount),
            (cat_id, exus_region, year, exus_amount),
        ]
        cur.executemany(
            "INSERT INTO commitment_amounts (category_id, region_id, year, amount) "
            "VALUES (?, ?, ?, ?)",
            rows,
        )


def _insert_combined_totals(cur: sqlite3.Cursor):
    """Insert the derived total for each year into the DB under region 'combined'."""
    combined_region_id = _get_region_id(cur, "combined")

    # Fetch all distinct years available in the dataset
    years = [r[0] for r in cur.execute("SELECT DISTINCT year FROM commitment_amounts").fetchall()]

    # Ensure a dedicated "total" category exists (create if missing)
    cur.execute(
        "INSERT OR IGNORE INTO commitment_categories (name) VALUES ('total')"
    )
    total_cat_id = _get_category_id(cur, "total")

    for year in years:
        # Sum *across all real categories* AND both regions – decoy categories
        # are included as well; we want the DB to be internally consistent.
        total_amount = cur.execute(
            """
            SELECT SUM(amount) FROM commitment_amounts
            WHERE year=?
            """,
            (year,),
        ).fetchone()[0]

        cur.execute(
            "INSERT INTO commitment_amounts (category_id, region_id, year, amount) "
            "VALUES (?, ?, ?, ?)",
            (total_cat_id, combined_region_id, year, total_amount),
        )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Schema
    _create_schema(cur)

    # 2. Dimension tables
    _insert_regions(cur)
    all_categories = list(BASE_DATA.keys()) + list(DECOY_DATA.keys())
    _insert_categories(cur, all_categories)

    # 3. Fact rows (US / outside-US split)
    for cat, ydata in BASE_DATA.items():
        _insert_amounts_for_category(cur, cat, ydata)
    for cat, ydata in DECOY_DATA.items():
        _insert_amounts_for_category(cur, cat, ydata)

    # 4. Derived combined totals
    _insert_combined_totals(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB should be saved.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
