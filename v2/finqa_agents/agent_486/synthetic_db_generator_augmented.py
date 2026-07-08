import argparse
import sqlite3
from pathlib import Path

"""Augmented synthetic-database generator (fixed version).

The original version crashed when it was executed **after** the minimal
`synthetic_db_generator.py` because the latter had already created a table
named `allowance_balances` that *lacked* the `company_id` column.  When this
augmented generator attempted to insert into `company_id`, SQLite raised
`OperationalError: table allowance_balances has no column named company_id`.

To make the script idempotent and robust against a pre-existing database that
might have an incompatible schema, we now DROP (if they exist) the tables that
we need before recreating them with the augmented schema.

The rest of the logic (seeding companies, balances, and movement details)
remains unchanged.
"""

TARGET_COMPANY_NAME = "Ecolab Inc."
DB_FILENAME_DEFAULT = "synthetic_finance.db"  # keep the same name so other modules continue to work

# -----------------------------------------------------------------------------
# Schema helpers
# -----------------------------------------------------------------------------

def drop_existing_tables(conn: sqlite3.Connection) -> None:
    """Remove old versions of our tables (if any) so we can build fresh ones."""
    cur = conn.cursor()
    # Disable FK constraints temporarily so drops do not error when dependent
    # tables exist.
    cur.execute("PRAGMA foreign_keys = OFF;")

    tables_to_drop = [
        "allowance_movements",
        "allowance_balances",
        "companies",
    ]
    for tbl in tables_to_drop:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    cur.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented schema (after dropping any legacy tables)."""
    drop_existing_tables(conn)

    cur = conn.cursor()

    # 1) companies table
    cur.execute(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # 2) allowance_balances with company_id FK
    cur.execute(
        """
        CREATE TABLE allowance_balances (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id         INTEGER NOT NULL REFERENCES companies(id),
            year               INTEGER NOT NULL,
            beginning_balance  INTEGER NOT NULL, -- in millions
            ending_balance     INTEGER NOT NULL, -- in millions
            UNIQUE(company_id, year)
        );
        """
    )

    # 3) allowance_movements (additional colour; not needed for final answer)
    cur.execute(
        """
        CREATE TABLE allowance_movements (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL REFERENCES companies(id),
            year          INTEGER NOT NULL,
            movement_type TEXT    NOT NULL,
            amount        INTEGER NOT NULL  -- in millions; can be negative
        );
        """
    )

    conn.commit()

# -----------------------------------------------------------------------------
# Data-seeding helpers
# -----------------------------------------------------------------------------

def seed_companies(cur: sqlite3.Cursor) -> None:
    companies = [
        (1, TARGET_COMPANY_NAME),
        (2, "FakeCo Industries"),
        (3, "TechXYZ Holdings"),
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES (?, ?)" , companies)


def seed_allowance_balances(cur: sqlite3.Cursor) -> None:
    # Data for the target company (id = 1)
    target_rows = [
        (1, 2016, 75, 68),
        (1, 2015, 77, 75),
        (1, 2014, 81, 77),
    ]

    # Distractor data for other companies
    distractor_rows = [
        (2, 2016, 40, 52),
        (2, 2015, 55, 40),
        (3, 2016, 120, 118),
        (3, 2015, 130, 120),
    ]

    cur.executemany(
        """
        INSERT INTO allowance_balances (company_id, year, beginning_balance, ending_balance)
        VALUES (?, ?, ?, ?);
        """,
        target_rows + distractor_rows,
    )


def seed_allowance_movements(cur: sqlite3.Cursor) -> None:
    movements_data = [
        # company_id, year, movement_type, amount (in millions)
        (1, 2016, "beginning", 75),
        (1, 2016, "bad_debt_expense", 20),
        (1, 2016, "write_offs", -25),
        (1, 2016, "other", -2),
        (1, 2016, "ending", 68),
        (1, 2015, "beginning", 77),
        (1, 2015, "bad_debt_expense", 26),
        (1, 2015, "write_offs", -22),
        (1, 2015, "other", -6),
        (1, 2015, "ending", 75),
        (2, 2016, "beginning", 40),
        (2, 2016, "bad_debt_expense", 18),
        (2, 2016, "write_offs", -5),
        (2, 2016, "ending", 52),
        (3, 2016, "beginning", 120),
        (3, 2016, "bad_debt_expense", 10),
        (3, 2016, "write_offs", -12),
        (3, 2016, "other", 0),
        (3, 2016, "ending", 118),
    ]

    cur.executemany(
        """
        INSERT INTO allowance_movements (company_id, year, movement_type, amount)
        VALUES (?, ?, ?, ?);
        """,
        movements_data,
    )


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    seed_companies(cur)
    seed_allowance_balances(cur)
    seed_allowance_movements(cur)
    conn.commit()

# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance database (with extra tables & data)."
    )
    parser.add_argument(
        "--output",
        default=DB_FILENAME_DEFAULT,
        help=f"Path to SQLite DB file (default: {DB_FILENAME_DEFAULT})",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
