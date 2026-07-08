import argparse
import os
import sqlite3
from typing import List, Tuple, Dict

"""
This augmented DB generator intentionally introduces a more elaborate schema and
additional, mostly irrelevant, data so that an agent must follow a slightly
longer reasoning chain (via the correct tools) to arrive at the figures that
matter for the final answer.

Schema overview (foreign-keys ON):

1. financial_year_groups
   id   INTEGER PRIMARY KEY
   label TEXT UNIQUE            e.g. "total", "2012", "2013-14", etc.

2. commitment_categories
   id   INTEGER PRIMARY KEY
   name TEXT  UNIQUE            e.g. "other purchase commitments"
   group_code TEXT              loose classification (noise for the agent)

3. commitment_amounts
   id            INTEGER PRIMARY KEY
   category_id   INTEGER  REFERENCES commitment_categories(id)
   year_group_id INTEGER  REFERENCES financial_year_groups(id)
   amount        REAL     NOT NULL              -- value in millions

4. sector_commitments (noise table)
   id            INTEGER PRIMARY KEY
   sector        TEXT                -- marketing, technology, etc.
   category_id   INTEGER  REFERENCES commitment_categories(id)
   projected_amount REAL             -- projected FUTURE commitments (irrelevant)

Views
-----
category_totals_view
    A convenience view that aggregates commitment_amounts by category across
    all year groups *except* the special group "total".  Note that for the
    categories we ultimately care about, the table also contains an explicit
    row with label = "total" in commitment_amounts, but the view provides an
    alternate (and potentially conflicting) route that could mislead a naïve
    agent if the data were inconsistent.  For the correct categories we keep
    the data consistent so both paths give the same answer.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# --------------------------------------------------------------------------------------
# Helper data used to populate the DB
# --------------------------------------------------------------------------------------

YEAR_GROUPS: List[str] = [
    "total",
    "2012",
    "2013-14",
    "2015-16",
    "later",
]

# Core categories we actually need + a handful of decoys.
CATEGORIES: List[Tuple[str, str]] = [
    ("noncancelable operating leases", "lease"),
    ("other purchase commitments", "operations"),
    ("total", "aggregate"),
    # Additional noise categories
    ("capital expenditure commitments", "capex"),
    ("service contracts", "service"),
    ("marketing commitments", "marketing"),
]

# Dollar amounts (in millions) for the categories we care about.
# The dictionary structure is: category_name -> year_group -> amount
CORE_AMOUNTS: Dict[str, Dict[str, float]] = {
    "noncancelable operating leases": {
        "total": 185.0,
        "2012": 31.0,
        "2013-14": 63.0,
        "2015-16": 57.0,
        "later": 34.0,
    },
    "other purchase commitments": {
        "total": 160.0,
        "2012": 112.0,
        "2013-14": 38.0,
        "2015-16": 10.0,
        # "later" intentionally omitted – NULL
    },
    "total": {
        "total": 345.0,
        "2012": 143.0,
        "2013-14": 101.0,
        "2015-16": 67.0,
        "later": 34.0,
    },
}

# For noise categories we generate deterministic pseudo-random amounts so the
# database looks realistic without affecting the answer.
NOISE_DEFAULTS = {
    "total": 200.0,
    "2012": 50.0,
    "2013-14": 60.0,
    "2015-16": 40.0,
    "later": 50.0,
}


# --------------------------------------------------------------------------------------
# DB construction functions
# --------------------------------------------------------------------------------------

def _reset_db(path: str):
    """Delete the DB file if it exists so runs are reproducible."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE financial_year_groups (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE commitment_categories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            group_code TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE commitment_amounts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            year_group_id INTEGER NOT NULL,
            amount        REAL     NOT NULL,
            FOREIGN KEY (category_id)   REFERENCES commitment_categories(id),
            FOREIGN KEY (year_group_id) REFERENCES financial_year_groups(id)
        );
        """
    )

    # A purely distractor table that looks relevant but isn't.
    cur.execute(
        """
        CREATE TABLE sector_commitments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            sector           TEXT NOT NULL,
            category_id      INTEGER NOT NULL,
            projected_amount REAL,
            FOREIGN KEY (category_id) REFERENCES commitment_categories(id)
        );
        """
    )

    # Convenience view that aggregates amounts excluding the explicit "total"
    cur.execute(
        """
        CREATE VIEW category_totals_view AS
        SELECT c.name AS category_name, SUM(a.amount) AS summed_amount
        FROM commitment_categories AS c
        JOIN commitment_amounts AS a ON a.category_id = c.id
        JOIN financial_year_groups AS y ON y.id = a.year_group_id
        WHERE y.label != 'total'
        GROUP BY c.name;
        """
    )

    conn.commit()


def _populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert year groups
    cur.executemany(
        "INSERT INTO financial_year_groups(label) VALUES (?);",
        [(label,) for label in YEAR_GROUPS],
    )

    # Insert categories with the supplied group_code
    cur.executemany(
        "INSERT INTO commitment_categories(name, group_code) VALUES (?, ?);",
        CATEGORIES,
    )

    conn.commit()


def _lookup_id(conn: sqlite3.Connection, table: str, column: str, value: str) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"{value} not found in {table}.{column}")
    return int(row[0])


def _populate_amounts(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to insert one amount row
    def insert_amount(cat_name: str, yr_label: str, amt: float):
        cat_id = _lookup_id(conn, "commitment_categories", "name", cat_name)
        yr_id = _lookup_id(conn, "financial_year_groups", "label", yr_label)
        cur.execute(
            """
            INSERT INTO commitment_amounts(category_id, year_group_id, amount)
            VALUES (?, ?, ?);
            """,
            (cat_id, yr_id, amt),
        )

    # First, load the core categories with their real amounts
    for cat_name, year_dict in CORE_AMOUNTS.items():
        for yr_label, amt in year_dict.items():
            # Some categories intentionally have missing year buckets (amt is None)
            if amt is not None:
                insert_amount(cat_name, yr_label, amt)

    # Then load noise categories with generated data
    import random
    random.seed(42)  # deterministic noise
    for cat_name, _group_code in CATEGORIES:
        if cat_name in CORE_AMOUNTS:
            continue  # already populated
        for yr_label in YEAR_GROUPS:
            base = NOISE_DEFAULTS[yr_label]
            noise_factor = random.uniform(0.8, 1.2)
            insert_amount(cat_name, yr_label, round(base * noise_factor, 1))

    conn.commit()


def _populate_sector_noise(conn: sqlite3.Connection):
    """Populate the distractor sector_commitments table with random links."""
    cur = conn.cursor()
    import random
    random.seed(99)

    sectors = ["technology", "retail", "energy", "finance", "healthcare"]
    # For each sector, link it to a random category.
    cur.execute("SELECT id FROM commitment_categories;")
    cat_ids = [row[0] for row in cur.fetchall()]

    rows = []
    for sector in sectors:
        for _ in range(3):  # three rows per sector
            cat_id = random.choice(cat_ids)
            projected_amt = round(random.uniform(20, 300), 2)
            rows.append((sector, cat_id, projected_amt))

    cur.executemany(
        "INSERT INTO sector_commitments(sector, category_id, projected_amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# --------------------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------------------

def create_database(path: str = DB_DEFAULT_PATH):
    _reset_db(path)
    conn = sqlite3.connect(path)

    try:
        _create_schema(conn)
        _populate_reference_tables(conn)
        _populate_amounts(conn)
        _populate_sector_noise(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB with more complex contractual commitment data.",
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
