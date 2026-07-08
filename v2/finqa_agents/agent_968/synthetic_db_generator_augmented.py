import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer SQLite database that models liquidity information for several
asset-management companies (including BlackRock).  The schema is intentionally
more granular than in the minimal environment so that an agent must perform
several hops to obtain the final answer.

Schema
------
1. companies
    id   INTEGER  PRIMARY KEY AUTOINCREMENT
    name TEXT     UNIQUE NOT NULL

2. cash_components
    company_id INTEGER  REFERENCES companies(id),
    year       INTEGER,
    component  TEXT,              -- e.g. "cash and cash equivalents ( 1 )"
    amount     INTEGER,           -- stored in millions of dollars, can be negative
    PRIMARY KEY (company_id, year, component)

   For every (company, year) there may be multiple component rows.  The agent
   must therefore select the relevant component before performing any
   comparison.

A few additional companies and irrelevant components are inserted to increase
noise and make tool usage mandatory.
"""

# ---------------------------------------------------------------------------
# Helpers to build the DB
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_components (
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            component  TEXT    NOT NULL,
            amount     INTEGER NOT NULL,
            PRIMARY KEY (company_id, year, component),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # Helpful index when querying by company + year + component
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_cash_comp_lookup ON cash_components(company_id, year, component);"
    )

    conn.commit()


def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    """Insert a company row and return its generated id (or existing id)."""
    cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?);", (name,))
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _prepare_cash_rows(company_id: int, data_by_year: Dict[int, Dict[str, int]]) -> List[Tuple[int, int, str, int]]:
    """Transform the nested dict into a flat list of tuples for executemany."""
    rows: List[Tuple[int, int, str, int]] = []
    for year, components in data_by_year.items():
        for component, amount in components.items():
            rows.append((company_id, year, component, amount))
    return rows


def populate_seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # -----------------------
    # 1. BlackRock (ground-truth company for the task)
    # -----------------------
    blackrock_id = _insert_company(cur, "BlackRock")
    blackrock_data = {
        2016: {
            "cash and cash equivalents ( 1 )": 6091,
            "cash and cash equivalents held by consolidated vres ( 2 )": -53,
            "credit facility 2014 undrawn": 4000,
        },
        2017: {
            "cash and cash equivalents ( 1 )": 6894,
            "cash and cash equivalents held by consolidated vres ( 2 )": -63,
            "credit facility 2014 undrawn": 4000,
        },
    }

    # -----------------------
    # 2. Vanguard (distractor)
    # -----------------------
    vanguard_id = _insert_company(cur, "Vanguard")
    vanguard_data = {
        2016: {
            "cash and cash equivalents ( 1 )": 5000,
            "cash and cash equivalents held by consolidated vres ( 2 )": -20,
            "credit facility 2014 undrawn": 3000,
        },
        2017: {
            "cash and cash equivalents ( 1 )": 5600,
            "cash and cash equivalents held by consolidated vres ( 2 )": -25,
            "credit facility 2014 undrawn": 3000,
        },
    }

    # -----------------------
    # 3. State Street (another distractor)
    # -----------------------
    state_street_id = _insert_company(cur, "State Street")
    state_street_data = {
        2016: {
            "cash and cash equivalents ( 1 )": 4100,
            "cash and cash equivalents held by consolidated vres ( 2 )": -15,
            "credit facility 2014 undrawn": 2500,
        },
        2017: {
            "cash and cash equivalents ( 1 )": 4500,
            "cash and cash equivalents held by consolidated vres ( 2 )": -18,
            "credit facility 2014 undrawn": 2500,
        },
    }

    # Collate all rows in one batch insert to keep things tidy.
    all_rows: List[Tuple[int, int, str, int]] = []
    all_rows.extend(_prepare_cash_rows(blackrock_id, blackrock_data))
    all_rows.extend(_prepare_cash_rows(vanguard_id, vanguard_data))
    all_rows.extend(_prepare_cash_rows(state_street_id, state_street_data))

    cur.executemany(
        """
        INSERT OR REPLACE INTO cash_components (company_id, year, component, amount)
        VALUES (?, ?, ?, ?);
        """,
        all_rows,
    )

    conn.commit()


def generate_database(output_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
