import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a *richer* SQLite database than the baseline version.  The
main objective is to keep the factual data necessary to answer the target
question while at the same time introducing additional tables, relationships
and misleading (yet plausible) data points that make the environment more
challenging for an autonomous agent.

Schema Overview
===============
1. disclosures
   id INTEGER  PK AUTOINCREMENT
   report_date TEXT     -- ISO-8601 (YYYY-MM-DD)

2. derivative_categories
   id INTEGER  PK AUTOINCREMENT
   name TEXT UNIQUE     -- e.g. "Agriculture", "Energy", "Metals", ...

3. derivative_notional
   id INTEGER  PK AUTOINCREMENT
   disclosure_id  INTEGER  FK -> disclosures(id)
   category_id    INTEGER  FK -> derivative_categories(id)
   notional_value REAL             -- value in millions USD

4. derivative_totals
   id INTEGER  PK AUTOINCREMENT
   disclosure_id INTEGER FK -> disclosures(id)
   total_net_notional REAL         -- *as reported* total (millions USD)

Notes on the Data
-----------------
* For the *latest* disclosure (2018-05-27) the numbers come straight from the
  scenario:
      total = 238.8
      agriculture = 147.9
      energy = 90.9
  To add distraction, we also insert values for two additional categories –
  "Metals" and "Livestock" – that *do not* affect the reported total (sum of
  categories intentionally differs from total).

* Older (and newer) disclosures contain random but consistent looking values
  so that an agent cannot naively pick the first row returned by a query and
  expect it to be the correct record.

The script is fully deterministic once the constant DATA block is defined;
there is no need for seeding the random module.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS disclosures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_notional (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            disclosure_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            notional_value REAL NOT NULL,
            FOREIGN KEY (disclosure_id) REFERENCES disclosures(id),
            FOREIGN KEY (category_id)   REFERENCES derivative_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            disclosure_id INTEGER NOT NULL,
            total_net_notional REAL NOT NULL,
            FOREIGN KEY (disclosure_id) REFERENCES disclosures(id)
        );
        """
    )

    conn.commit()


def seed_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert the canonical set of categories and return a mapping name -> id."""
    categories = ["Agriculture", "Energy", "Metals", "Livestock"]
    cur = conn.cursor()
    for name in categories:
        cur.execute(
            "INSERT OR IGNORE INTO derivative_categories (name) VALUES (?);", (name,)
        )
    conn.commit()

    # Fetch back the ids.
    cur.execute("SELECT id, name FROM derivative_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def insert_disclosure(
    conn: sqlite3.Connection,
    report_date: str,
    category_values: Dict[str, float],
    total: float,
    category_name_to_id: Dict[str, int],
):
    """Helper that inserts one disclosure row plus related records."""
    cur = conn.cursor()

    # 1) insert into disclosures
    cur.execute("INSERT INTO disclosures (report_date) VALUES (?);", (report_date,))
    disclosure_id = cur.lastrowid

    # 2) insert category breakdown
    for name, value in category_values.items():
        category_id = category_name_to_id[name]
        cur.execute(
            """
            INSERT INTO derivative_notional (disclosure_id, category_id, notional_value)
            VALUES (?, ?, ?);
            """,
            (disclosure_id, category_id, value),
        )

    # 3) insert total (this may or may not equal the sum of category_values)
    cur.execute(
        "INSERT INTO derivative_totals (disclosure_id, total_net_notional) VALUES (?, ?);",
        (disclosure_id, total),
    )

    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Populate the database with several disclosures including distractors."""
    category_name_to_id = seed_categories(conn)

    # ---- disclosure for 2016-05-29 (distractor) ----
    insert_disclosure(
        conn,
        report_date="2016-05-29",
        category_values={
            "Agriculture": 95.0,
            "Energy": 120.0,
            "Metals": 80.0,
            "Livestock": 12.0,
        },
        total=287.0,
        category_name_to_id=category_name_to_id,
    )

    # ---- disclosure for 2017-05-28 (distractor) ----
    insert_disclosure(
        conn,
        report_date="2017-05-28",
        category_values={
            "Agriculture": 110.4,
            "Energy": 89.6,
            "Metals": 34.0,
            "Livestock": 15.0,
        },
        total=245.0,
        category_name_to_id=category_name_to_id,
    )

    # ---- disclosure for 2018-05-27 (the *target* record) ----
    insert_disclosure(
        conn,
        report_date="2018-05-27",
        category_values={
            "Agriculture": 147.9,
            "Energy": 90.9,
            # Extra misleading categories that do *not* affect the official total
            "Metals": 40.0,
            "Livestock": 8.0,
        },
        total=238.8,  # as officially reported in the scenario text
        category_name_to_id=category_name_to_id,
    )

    # ---- disclosure for 2019-05-26 (distractor – newer date) ----
    insert_disclosure(
        conn,
        report_date="2019-05-26",
        category_values={
            "Agriculture": 165.0,
            "Energy": 92.0,
            "Metals": 55.0,
            "Livestock": 10.0,
        },
        total=322.0,
        category_name_to_id=category_name_to_id,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created / overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists (helps when user passes nested paths)
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
