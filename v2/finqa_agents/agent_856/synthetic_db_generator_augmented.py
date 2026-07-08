import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic database generator for the Entergy net-revenue scenario
===========================================================================

The first (minimal) version of the DB was created by *synthetic_db_generator.py*.
That file defined a simple two-column table `net_revenue_year (year, net_revenue)`.

In this **augmented** version we extend the schema – `net_revenue_year` now has a
third column `notes TEXT` and we add several extra tables.  Consequently, if we
reuse the *same* SQLite file (``synthetic_finance.db``) we must guarantee that
no leftover tables with an incompatible layout remain.  The easiest and most
robust way is to **DROP** any pre-existing tables before creating the new ones.
This file therefore starts by dropping the tables unconditionally and then
re-creates them with the richer schema.

The ground-truth data (2015 → 2016 variance of +289 million for *retail electric
price*) is preserved, but we also inject plenty of distractors so that an agent
must follow the intended multi-hop reasoning path to obtain the correct answer
(82.6 %).
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

###############################################################################
# Schema helpers
###############################################################################

def _drop_tables(cur: sqlite3.Cursor):
    """Remove any tables that might have been created by the *minimal* generator.

    This step prevents schema clashes (e.g., the old `net_revenue_year` lacked
    the `notes` column, which would cause `INSERT` statements with 3 values to
    fail).  We simply drop the known table names if they exist.
    """
    tables = [
        "net_revenue_year",
        "variance_category",
        "variance_item",
        "variance_value",
        "operating_income_year",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")


def _build_schema(cur: sqlite3.Cursor):
    """Create the *augmented* schema from scratch."""

    # 1) Yearly net revenue (now with a notes column)
    cur.execute(
        """
        CREATE TABLE net_revenue_year (
            year INTEGER PRIMARY KEY,
            net_revenue REAL,
            notes TEXT
        )
        """
    )

    # 2) Categorical grouping for variance items – mostly cosmetic noise
    cur.execute(
        """
        CREATE TABLE variance_category (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE
        )
        """
    )

    # 3) Individual variance items
    cur.execute(
        """
        CREATE TABLE variance_item (
            item_id INTEGER PRIMARY KEY,
            category_id INTEGER,
            item_name TEXT UNIQUE,
            FOREIGN KEY(category_id) REFERENCES variance_category(category_id)
        )
        """
    )

    # 4) Year-on-year variance values
    cur.execute(
        """
        CREATE TABLE variance_value (
            vv_id INTEGER PRIMARY KEY,
            item_id INTEGER,
            from_year INTEGER,
            to_year INTEGER,
            amount REAL,
            FOREIGN KEY(item_id)   REFERENCES variance_item(item_id),
            FOREIGN KEY(from_year) REFERENCES net_revenue_year(year),
            FOREIGN KEY(to_year)   REFERENCES net_revenue_year(year)
        )
        """
    )

    # 5) Totally irrelevant distraction table
    cur.execute(
        """
        CREATE TABLE operating_income_year (
            year INTEGER PRIMARY KEY,
            operating_income REAL
        )
        """
    )

###############################################################################
# Data population helpers
###############################################################################

def _populate_net_revenue(cur: sqlite3.Cursor):
    """Insert synthetic net-revenue figures (millions of USD)."""
    rows = [
        (2013, 5300.0, "Synthetic record – baseline year"),
        (2014, 5520.0, "Synthetic record – pre-period"),
        (2015, 5829.0, "Business combination year"),
        (2016, 6179.0, "Post-combination year"),
        (2017, 6450.0, "Synthetic record – out of scope"),
    ]
    cur.executemany("INSERT INTO net_revenue_year VALUES (?, ?, ?)", rows)


def _populate_operating_income(cur: sqlite3.Cursor):
    rng = random.Random(7)
    for year in range(2013, 2018):
        cur.execute(
            "INSERT INTO operating_income_year VALUES (?, ?)",
            (year, round(rng.uniform(1000, 1500), 2)),
        )


def _populate_variances(cur: sqlite3.Cursor):
    # 1) Categories
    categories = [
        "Price Effects",
        "Regulatory Adjustments",
        "External Factors",
        "Legislation",
        "Miscellaneous",
    ]
    cur.executemany(
        "INSERT INTO variance_category (category_name) VALUES (?)",
        [(c,) for c in categories],
    )

    # Helper: fetch category_id quickly
    def cat_id(name: str) -> int:
        cur.execute("SELECT category_id FROM variance_category WHERE category_name = ?", (name,))
        return cur.fetchone()[0]

    # 2) Variance items (some real, some distractors)
    items = {
        "retail electric price": "Price Effects",
        "louisiana business combination customer credits": "Regulatory Adjustments",
        "volume/weather": "External Factors",
        "louisiana act 55 financing savings obligation": "Legislation",
        "other": "Miscellaneous",
        # extra noise
        "fuel cost": "Price Effects",
        "generation mix": "External Factors",
        "currency translation": "Miscellaneous",
    }
    for iname, cname in items.items():
        cur.execute(
            "INSERT INTO variance_item (category_id, item_name) VALUES (?, ?)",
            (cat_id(cname), iname),
        )

    # Helper: item_id
    def iid(name: str) -> int:
        cur.execute("SELECT item_id FROM variance_item WHERE item_name = ?", (name,))
        return cur.fetchone()[0]

    # 3) Variance values for 2015 ➜ 2016 (ground truth window)
    truth_rows = [
        ("retail electric price", 289.0),
        ("louisiana business combination customer credits", 107.0),
        ("volume/weather", 14.0),
        ("louisiana act 55 financing savings obligation", -17.0),
        ("other", -43.0),
    ]
    for item_name, amt in truth_rows:
        cur.execute(
            "INSERT INTO variance_value (item_id, from_year, to_year, amount) VALUES (?, 2015, 2016, ?)",
            (iid(item_name), amt),
        )

    # 4) Random distractor windows
    rng = random.Random(42)
    other_windows = [(2013, 2014), (2014, 2015), (2016, 2017)]
    for fy, ty in other_windows:
        for item_name in items:
            cur.execute(
                "INSERT INTO variance_value (item_id, from_year, to_year, amount) VALUES (?, ?, ?, ?)",
                (iid(item_name), fy, ty, round(rng.uniform(-120, 300), 1)),
            )

###############################################################################
# Entry-point
###############################################################################

def create_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _drop_tables(cur)      # Remove old minimal schema (if any)
    _build_schema(cur)     # Create fresh augmented schema
    _populate_net_revenue(cur)
    _populate_operating_income(cur)
    _populate_variances(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser("Generate **augmented** synthetic SQLite DB for Entergy scenario")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")
