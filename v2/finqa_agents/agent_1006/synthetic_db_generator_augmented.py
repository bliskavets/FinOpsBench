import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
---------------------------------------------------------------
Augmented version of the synthetic finance database builder.
The bug in the previous revision was an erroneous INSERT statement
that specified *five* placeholders for *four* target columns and had
no parameter tuple attached to it.  This file removes that statement
and keeps the correct INSERT that follows, so the database builds
cleanly again.
"""

###############################################################################
# Helper-level DDL / DML functions
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            group_name  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_alias (
            alias        TEXT PRIMARY KEY,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            period       TEXT    NOT NULL,   -- 'FY', 'Q1' … 'Q4'
            amount       REAL    NOT NULL,
            FOREIGN KEY (year_id)     REFERENCES years(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    conn.commit()


def insert_years(conn: sqlite3.Connection, years) -> None:
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO years (year) VALUES (?);", [(y,) for y in years])
    conn.commit()


def insert_categories_and_aliases(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    categories = [
        ("cash provided by operating activities", "cash_flow"),
        ("cash used in investing activities", "cash_flow"),
        ("cash used in financing activities", "cash_flow"),
        ("cash used in marketing activities", "cash_flow"),  # decoy
        ("interest income", "income_statement"),             # decoy
        ("revenue", "income_statement"),                    # decoy
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name, group_name) VALUES (?,?);",
        categories,
    )
    conn.commit()

    # Build alias map (name ➜ id)
    cur.execute("SELECT id, name FROM categories;")
    name_to_id = {row[1]: row[0] for row in cur.fetchall()}

    alias_pairs = [
        ("operating cash", name_to_id["cash provided by operating activities"]),
        ("investing activities", name_to_id["cash used in investing activities"]),
        ("financing activities", name_to_id["cash used in financing activities"]),
        ("marketing spend", name_to_id["cash used in marketing activities"]),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO category_alias (alias, category_id) VALUES (?,?);",
        alias_pairs,
    )
    conn.commit()


def _get_scalar(conn: sqlite3.Connection, sql: str, param):
    cur = conn.cursor()
    cur.execute(sql, (param,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Lookup failed for parameter {param!r} in query: {sql}")
    return res[0]


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    return _get_scalar(conn, "SELECT id FROM years WHERE year = ?;", year)


def get_category_id(conn: sqlite3.Connection, name: str) -> int:
    return _get_scalar(conn, "SELECT id FROM categories WHERE name = ?;", name)


def populate_cash_flows(conn: sqlite3.Connection) -> None:
    """Insert both the *relevant* rows and additional noise rows."""

    # Canonical FY figures taken from the scenario
    canonical = {
        2006: {
            "cash provided by operating activities": 2880,
            "cash used in investing activities": -2042,
            "cash used in financing activities": -784,
        },
        2005: {
            "cash provided by operating activities": 2595,
            "cash used in investing activities": -2047,
            "cash used in financing activities": -752,
        },
        2004: {
            "cash provided by operating activities": 2257,
            "cash used in investing activities": -1732,
            "cash used in financing activities": -75,
        },
    }

    cur = conn.cursor()

    for yr in range(2003, 2009):
        year_id = get_year_id(conn, yr)

        for cat_name in [
            "cash provided by operating activities",
            "cash used in investing activities",
            "cash used in financing activities",
            "cash used in marketing activities",  # decoy category
        ]:
            cat_id = get_category_id(conn, cat_name)

            # Determine FY amount – canonical if available else random noise
            if yr in canonical and cat_name in canonical[yr]:
                amount_fy = canonical[yr][cat_name]
            else:
                sign = -1 if "used" in cat_name else 1
                amount_fy = sign * random.randint(50, 2500)

            # Insert FY record
            cur.execute(
                "INSERT INTO cash_flow (year_id, category_id, period, amount) VALUES (?,?,?,?);",
                (year_id, cat_id, "FY", float(amount_fy)),
            )

            # Insert quarterly noise (does *not* necessarily sum to FY)
            for q in ("Q1", "Q2", "Q3", "Q4"):
                noise_amount = float(amount_fy / 4 + random.randint(-100, 100))
                cur.execute(
                    "INSERT INTO cash_flow (year_id, category_id, period, amount) VALUES (?,?,?,?);",
                    (year_id, cat_id, q, noise_amount),
                )

    conn.commit()

###############################################################################
# Orchestration helpers
###############################################################################

def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # rebuild from scratch each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_years(conn, range(2003, 2009))
        insert_categories_and_aliases(conn)
        populate_cash_flows(conn)
    finally:
        conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Build the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path of the SQLite DB to create (will overwrite if exists).",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic finance database created at {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
