import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates an *augmented* synthetic SQLite database that is more
realistic – and therefore harder for an agent to navigate – than the minimal
version delivered in step-2.  The schema has been expanded from 1 table to 4
inter-related tables and contains a mixture of relevant *and* distractor data.
Yet, all the information required to answer the target question

    "what percent of the total common stock is under the vertex 401 ( k ) plan?"

remains present (although now spread across several hops).

Schema overview
===============
1.   plan_categories
       category_id  INTEGER  PK
       category_name TEXT    UNIQUE

2.   plans
       plan_id      INTEGER  PK
       plan_name    TEXT     UNIQUE
       category_id  INTEGER  FK -> plan_categories.category_id

3.   yearly_plan_shares   -- *one row per (plan, fiscal_year)*
       plan_id      INTEGER  FK -> plans.plan_id
       fiscal_year  INTEGER
       shares_kt    INTEGER        (shares reserved, in thousands)
       PRIMARY KEY (plan_id, fiscal_year)

4.   plan_aliases         -- allows look-ups by various textual aliases
       alias_name  TEXT PRIMARY KEY
       plan_id     INTEGER  FK -> plans.plan_id

Relevant data (fiscal_year = 2005)
----------------------------------
  • Stock and Option Plans ............ 17 739 (k-shares)
  • Vertex Purchase Plan ..............     842 (k-shares)
  • Vertex 401(k) Plan ................     270 (k-shares)

Irrelevant / noisy data
-----------------------
Several extra categories, plans and yearly share rows are generated so that
simple SUMs or naive keyword filtering are less likely to succeed.

Usage
-----
python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create the full augmented schema (4 tables, foreign keys enabled)."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS plan_aliases;
        DROP TABLE IF EXISTS yearly_plan_shares;
        DROP TABLE IF EXISTS plans;
        DROP TABLE IF EXISTS plan_categories;

        CREATE TABLE plan_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE plans (
            plan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name    TEXT UNIQUE NOT NULL,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES plan_categories(category_id)
        );

        CREATE TABLE yearly_plan_shares (
            plan_id     INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            shares_kt   INTEGER NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        CREATE TABLE plan_aliases (
            alias_name TEXT PRIMARY KEY,
            plan_id    INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )


def _insert_core_data(cur: sqlite3.Cursor) -> None:
    """Insert the three *relevant* plans and their 2005 share counts."""
    # 1) Categories ---------------------------------------------------------
    categories = [
        "Equity Compensation Plans",
        "Benefit Plans",
        "Deferred Compensation Plans",
        "Miscellaneous"
    ]
    cur.executemany("INSERT INTO plan_categories (category_name) VALUES (?);",
                    [(c,) for c in categories])

    # Helper – fetch category_id by name
    def cat_id(name: str) -> int:
        cur.execute("SELECT category_id FROM plan_categories WHERE category_name = ?;", (name,))
        return cur.fetchone()[0]

    # 2) Plans --------------------------------------------------------------
    plans: List[Tuple[str, str]] = [
        ("Stock and Option Plans", "Equity Compensation Plans"),
        ("Vertex Purchase Plan", "Benefit Plans"),
        ("Vertex 401(k) Plan", "Benefit Plans"),
    ]
    cur.executemany(
        "INSERT INTO plans (plan_name, category_id) VALUES (?, ?);",
        [(name, cat_id(cat)) for name, cat in plans]
    )

    # 3) Share counts for fiscal_year = 2005 -------------------------------
    relevant_shares = {
        "Stock and Option Plans": 17739,
        "Vertex Purchase Plan": 842,
        "Vertex 401(k) Plan": 270,
    }
    for plan_name, shares in relevant_shares.items():
        cur.execute("SELECT plan_id FROM plans WHERE plan_name = ?;", (plan_name,))
        pid = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO yearly_plan_shares (plan_id, fiscal_year, shares_kt) VALUES (?, ?, ?);",
            (pid, 2005, shares),
        )

    # 4) Aliases (so agents may need an extra hop) -------------------------
    aliases = [
        ("Common Stock under Stock and Option Plans", "Stock and Option Plans"),
        ("Vertex 401 ( k ) Plan", "Vertex 401(k) Plan"),  # Note the spaced variant
        ("ESPP", "Vertex Purchase Plan"),
    ]
    for alias, canonical in aliases:
        cur.execute("SELECT plan_id FROM plans WHERE plan_name = ?;", (canonical,))
        pid = cur.fetchone()[0]
        cur.execute("INSERT INTO plan_aliases (alias_name, plan_id) VALUES (?, ?);", (alias, pid))


def _insert_noise_data(cur: sqlite3.Cursor, n_extra_plans: int = 20) -> None:
    """Generate additional random plans, categories and yearly rows to add noise."""
    # Ensure there is at least one extra category if n_extra_plans > 0
    cur.execute("SELECT COUNT(*) FROM plan_categories;")
    existing_cats = cur.fetchone()[0]
    extra_needed = max(0, 5 - existing_cats)  # arbitrary target of 5 total categories
    for i in range(extra_needed):
        cur.execute(
            "INSERT INTO plan_categories (category_name) VALUES (?);",
            (f"Auxiliary Category {i+1}",)
        )

    # Fetch all category_ids for sampling
    cur.execute("SELECT category_id FROM plan_categories;")
    category_ids = [row[0] for row in cur.fetchall()]

    # Add random extra plans
    for i in range(n_extra_plans):
        pname = f"Synthetic Plan {i+1}"
        cat_id_random = random.choice(category_ids)
        cur.execute(
            "INSERT INTO plans (plan_name, category_id) VALUES (?, ?);",
            (pname, cat_id_random)
        )
        cur.execute("SELECT plan_id FROM plans WHERE plan_name = ?;", (pname,))
        pid = cur.fetchone()[0]

        # Create 1-3 random yearly entries per plan, across 2003-2007
        for year in random.sample(range(2003, 2008), k=random.randint(1, 3)):
            shares = random.randint(50, 20000)  # random in thousands
            cur.execute(
                "INSERT INTO yearly_plan_shares (plan_id, fiscal_year, shares_kt) VALUES (?, ?, ?);",
                (pid, year, shares)
            )

        # Add 0-2 random aliases
        for j in range(random.randint(0, 2)):
            alias = f"Alias_{i+1}_{j+1}"
            cur.execute(
                "INSERT OR IGNORE INTO plan_aliases (alias_name, plan_id) VALUES (?, ?);",
                (alias, pid)
            )


def create_augmented_db(db_path: Path) -> None:
    """Create and populate the augmented SQLite database at *db_path*."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_core_data(cur)
    _insert_noise_data(cur, n_extra_plans=30)  # add plenty of distractors

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for the finance scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()
    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
