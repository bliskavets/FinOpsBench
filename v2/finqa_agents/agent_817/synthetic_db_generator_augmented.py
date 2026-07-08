import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This script builds a richer / more granular SQLite schema than the one used
# in the "basic" setup.  The answer to the accounting question is still fully
# derivable from the data that are inserted, but there are additional tables,
# categories and noisy facts whose only purpose is to increase the search space
# for a reasoning agent.
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    """Create a multi-table schema that normalises the expenditure data."""
    cur = conn.cursor()

    # A reference table with one row per fiscal year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY,
            commentary TEXT
        );
        """
    )

    # A reference table for expenditure categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expenditure_categories (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category_type TEXT NOT NULL,  -- e.g. 'second_generation', 'first_generation', etc.
            notes TEXT
        );
        """
    )

    # A link table that stores the numeric value for a (year, category) pair
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_expenditures (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,  -- in thousands USD
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year) REFERENCES years(year),
            FOREIGN KEY (category_id) REFERENCES expenditure_categories(id)
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection) -> None:
    """Fill the `years` and `expenditure_categories` reference tables."""
    cur = conn.cursor()

    # Years we are interested in (add a couple of irrelevant ones for noise)
    years_data = [
        (2013, "Comparative prior year – mostly irrelevant"),
        (2014, "Comparative prior year – disclosure base"),
        (2015, "Year of interest"),
        (2016, "Most recent period"),
        (2017, "Budgeted – forward looking, not actuals"),
    ]
    cur.executemany("INSERT OR IGNORE INTO years (year, commentary) VALUES (?, ?);", years_data)

    # Expenditure categories.  IDs are assigned manually for determinism.
    categories = [
        (1, "second_generation_leasing_costs", "second_generation", "Direct leasing costs"),
        (2, "second_generation_tenant_improvements", "second_generation", "TI for second gen"),
        (3, "building_improvements", "second_generation", "Capitalised building upgrades"),
        (4, "other_deferred_leasing_costs", "deferred_leasing", "Capitalised leasing costs – other"),
        # Decoys / noise
        (5, "first_generation_leasing_costs", "first_generation", "Leasing costs first gen"),
        (6, "marketing_expenses", "operating", "Period expense – not capitalised"),
        (7, "sg_and_a", "opex", "Overhead – expensed"),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO expenditure_categories (id, name, category_type, notes)
        VALUES (?, ?, ?, ?);
        """,
        categories,
    )

    conn.commit()


def populate_fact_table(conn: sqlite3.Connection) -> None:
    """Insert the numeric amounts for every (year, category) we care about."""

    # Helper – map category name to ID for readability
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM expenditure_categories;")
    name_to_id = {name: cid for cid, name in cur.fetchall()}

    def cid(cat_name: str) -> int:
        return name_to_id[cat_name]

    # Amounts (in thousands of USD) – the key rows needed for the answer are
    # explicitly included; additional rows act as distractors.
    data = [
        # ---------- 2015 (the focal year) ----------
        (2015, cid("second_generation_leasing_costs"), 24471),
        (2015, cid("second_generation_tenant_improvements"), 28681),
        (2015, cid("building_improvements"), 8748),
        (2015, cid("other_deferred_leasing_costs"), 30790),  # <- denominator we need
        # noise rows for 2015
        (2015, cid("marketing_expenses"), 1250),
        (2015, cid("first_generation_leasing_costs"), 15890),

        # ---------- 2016 ----------
        (2016, cid("second_generation_leasing_costs"), 27029),
        (2016, cid("second_generation_tenant_improvements"), 24622),
        (2016, cid("building_improvements"), 7698),
        (2016, cid("other_deferred_leasing_costs"), 38410),
        (2016, cid("marketing_expenses"), 1800),

        # ---------- 2014 ----------
        (2014, cid("second_generation_leasing_costs"), 37898),
        (2014, cid("second_generation_tenant_improvements"), 51699),
        (2014, cid("building_improvements"), 9224),
        (2014, cid("other_deferred_leasing_costs"), 31503),
        (2014, cid("marketing_expenses"), 1500),

        # Older / future years as red-herrings
        (2013, cid("second_generation_leasing_costs"), 35000),
        (2017, cid("second_generation_leasing_costs"), 29000),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO yearly_expenditures (year, category_id, amount)
        VALUES (?, ?, ?);
        """,
        data,
    )

    conn.commit()


def build_database(db_path: str) -> None:
    """High level helper that (re)creates the DB from scratch."""
    # Delete existing file so we start fresh every time
    p = Path(db_path)
    if p.exists():
        p.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_fact_table(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the generated SQLite database should be stored",
    )
    args = parser.parse_args()

    build_database(args.output)
