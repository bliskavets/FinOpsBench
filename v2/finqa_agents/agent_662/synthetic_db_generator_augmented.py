import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an *augmented* version of the synthetic finance SQLite database that
contains a richer, more fragmented schema and various irrelevant rows designed
to make tool-based reasoning harder.  This script **overwrites** any pre-existing
`synthetic_finance.db` file (or the file given via `--output`) so that schema
mismatches with earlier, simpler generators cannot occur.

Schema
======
1. categories
       category_id  INTEGER  PK
       name         TEXT
       basis_type   TEXT   ('GAAP', 'Non-GAAP', …)

2. capital_expenditures
       record_id    INTEGER  PK
       category_id  INTEGER  FK → categories.category_id
       fiscal_year  INTEGER
       amount       REAL     -- USD millions

3. projects                -- purely distractive
       project_id   INTEGER  PK
       name         TEXT
       start_year   INTEGER

4. project_expenditures    -- purely distractive
       record_id    INTEGER  PK
       project_id   INTEGER  FK → projects.project_id
       category_id  INTEGER  FK → categories.category_id
       amount       REAL
"""

###############################################################################
#                                DDL helpers                                  #
###############################################################################

def _drop_existing_tables(conn: sqlite3.Connection) -> None:
    """Drop tables created by previous versions so that the new schema
    (with `record_id`, etc.) can be created without conflicts."""

    cur = conn.cursor()
    for tbl in [
        "project_expenditures",
        "projects",
        "capital_expenditures",
        "categories",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")
    conn.commit()


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            name        TEXT    NOT NULL,
            basis_type  TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE capital_expenditures (
            record_id    INTEGER PRIMARY KEY,
            category_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    # --------------   Distraction tables   --------------
    cur.execute(
        """
        CREATE TABLE projects (
            project_id  INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            start_year  INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE project_expenditures (
            record_id   INTEGER PRIMARY KEY,
            project_id  INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL,
            FOREIGN KEY (project_id)  REFERENCES projects(project_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    conn.commit()

###############################################################################
#                              Data population                                #
###############################################################################

def _populate_categories(cur: sqlite3.Cursor) -> None:
    categories: List[Tuple[int, str, str]] = [
        (1, "Additions to Plant and Equipment", "GAAP"),
        (2, "Capital Expenditures", "GAAP"),
        (3, "Capital Lease Expenditures", "Non-GAAP"),
        (4, "Capital Expenditures", "Non-GAAP"),
        (5, "Investments in Affiliates", "GAAP"),
    ]
    cur.executemany(
        "INSERT INTO categories(category_id, name, basis_type) VALUES (?,?,?);",
        categories,
    )


def _populate_capital_expenditures(cur: sqlite3.Cursor) -> None:
    cat = {
        "plant_gaap": 1,
        "capex_gaap": 2,
        "lease_nongaap": 3,
        "capex_nongaap": 4,
        "invest_gaap": 5,
    }

    rows: List[Tuple[int, int, int, float]] = [
        # record_id, category_id, fiscal_year, amount
        (1,  cat["plant_gaap"],   2014, 1362.7),
        (2,  cat["plant_gaap"],   2015, 1265.6),
        (3,  cat["plant_gaap"],   2016, 1055.8),

        (10, cat["capex_gaap"],   2014, 1360.7),
        (11, cat["capex_gaap"],   2015, 1304.4),  # ← relevant
        (12, cat["capex_gaap"],   2016, 1055.8),  # ← relevant

        (20, cat["lease_nongaap"], 2014, 202.4),
        (21, cat["lease_nongaap"], 2015, 95.6),
        (22, cat["lease_nongaap"], 2016, 27.2),

        (30, cat["capex_nongaap"], 2014, 1563.6),
        (31, cat["capex_nongaap"], 2015, 1678.4),
        (32, cat["capex_nongaap"], 2016, 1083.0),

        (40, cat["invest_gaap"],  2015, 4.3),
        (41, cat["invest_gaap"],  2016, 2014.0),  # intentionally absurd
    ]

    cur.executemany(
        """
        INSERT INTO capital_expenditures(record_id, category_id, fiscal_year, amount)
        VALUES (?,?,?,?);
        """,
        rows,
    )


def _populate_noise(cur: sqlite3.Cursor) -> None:
    projects = [
        (1, "Jazan Industrial Gas Facility", 2015),
        (2, "China Gasification Plant", 2014),
        (3, "Steel Industry Oxygen Supply", 2013),
    ]

    cur.executemany(
        "INSERT INTO projects(project_id, name, start_year) VALUES (?,?,?);",
        projects,
    )

    proj_exp = [
        (1, 1, 2, 500.0),  # project 1, capex_gaap
        (2, 1, 3, 100.0),  # project 1, lease_nongaap
        (3, 2, 2, 650.0),
        (4, 3, 2, 400.0),
    ]

    cur.executemany(
        "INSERT INTO project_expenditures(record_id, project_id, category_id, amount) VALUES (?,?,?,?);",
        proj_exp,
    )

###############################################################################
#                                    main                                     #
###############################################################################

def _populate_all(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    _populate_categories(cur)
    _populate_capital_expenditures(cur)
    _populate_noise(cur)
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB filename to write")
    args = parser.parse_args()

    # Remove the existing DB file entirely to guarantee a clean schema.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        _drop_existing_tables(conn)
        _create_schema(conn)
        _populate_all(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
