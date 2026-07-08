import argparse
import os
import sqlite3
import random

"""
Fixed synthetic_db_generator_augmented.py
----------------------------------------
The previous version failed when the file *synthetic_finance.db* already
existed because the old (simpler) schema from step-2 was still present.  The
`CREATE TABLE IF NOT EXISTS ...` statements therefore kept the obsolete table
`rental_expenses` that lacked the new columns (`company_id`, `category_id`,
`year_id`).  When the script then tried to insert rows with those columns the
run crashed with:

    sqlite3.OperationalError: table rental_expenses has no column named company_id

The fix is simple: *always* build the augmented schema from a clean slate.  We
explicitly drop any pre-existing tables that might conflict before creating the
new, normalised schema.

The rest of the logic (data seeding, distractors, etc.) is unchanged, except
for very minor refactors to keep the code tidy.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def reset_schema(conn: sqlite3.Connection) -> None:
    """Drop legacy tables if they exist so we can create the **augmented**
    schema even when the database file already contains a basic schema from
    step-2 runs.
    """
    cur = conn.cursor()
    # Disable FK checks while we tear everything down
    cur.execute("PRAGMA foreign_keys = OFF;")

    # Drop in dependency order: children → parents
    cur.executescript(
        """
        DROP TABLE IF EXISTS rental_expense_notes;
        DROP TABLE IF EXISTS rental_expenses;
        DROP TABLE IF EXISTS rental_categories;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS companies;
        """
    )
    conn.commit()
    cur.execute("PRAGMA foreign_keys = ON;")


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the *augmented* schema from scratch."""
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE rental_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE rental_expenses (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            year_id      INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            FOREIGN KEY(company_id)  REFERENCES companies(id),
            FOREIGN KEY(category_id) REFERENCES rental_categories(id),
            FOREIGN KEY(year_id)     REFERENCES years(id),
            UNIQUE(company_id, category_id, year_id)
        );

        CREATE TABLE rental_expense_notes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id INTEGER NOT NULL,
            note       TEXT,
            FOREIGN KEY(expense_id) REFERENCES rental_expenses(id)
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Dimension table seeding
# ---------------------------------------------------------------------------

def seed_dimension_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    companies = [
        "Marathon Oil Corporation",  # target
        "Alpha Energy Ltd.",         # distractor
        "Beta Refining Inc."          # distractor
    ]
    years = [2005, 2006, 2007, 2008, 2009]  # include extra noise years
    categories = [
        "minimum rental (a)",
        "contingent rental",
        "sublease rentals",
        "net rental expense",
        "maintenance fee",  # unrelated category
    ]

    cur.executemany("INSERT INTO companies(name) VALUES (?);", [(c,) for c in companies])
    cur.executemany("INSERT INTO years(year) VALUES (?);", [(y,) for y in years])
    cur.executemany("INSERT INTO rental_categories(name) VALUES (?);", [(c,) for c in categories])
    conn.commit()

# ---------------------------------------------------------------------------
# Fact table seeding
# ---------------------------------------------------------------------------

def _get_id(cur, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{value!r} not found in {table}.{column}")
    return row[0]


def seed_fact_table(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cid_marathon = _get_id(cur, "companies", "name", "Marathon Oil Corporation")
    cid_alpha    = _get_id(cur, "companies", "name", "Alpha Energy Ltd.")
    cid_beta     = _get_id(cur, "companies", "name", "Beta Refining Inc.")

    cat_contingent = _get_id(cur, "rental_categories", "name", "contingent rental")

    # ---------------------------------------------------------------------
    # 1. Insert the *real* data for the target company/years
    # ---------------------------------------------------------------------
    real_data = [
        (cid_marathon, cat_contingent, 2008, 22.0),
        (cid_marathon, cat_contingent, 2007, 33.0),
        (cid_marathon, cat_contingent, 2006, 28.0),
    ]

    # ---------------------------------------------------------------------
    # 2. Generate distractor rows
    # ---------------------------------------------------------------------
    random.seed(42)
    distractors = []
    for company_id in (cid_marathon, cid_alpha, cid_beta):
        for yr in (2005, 2006, 2007, 2008, 2009):
            # Skip if this (company, year) is one of our real rows
            if company_id == cid_marathon and yr in (2006, 2007, 2008):
                continue
            amt = round(random.uniform(10.0, 40.0), 1)
            distractors.append((company_id, cat_contingent, yr, amt))

    # Add noise for *other* rental categories
    other_categories = [
        "minimum rental (a)",
        "sublease rentals",
        "net rental expense",
        "maintenance fee",
    ]
    for company_id in (cid_marathon, cid_alpha, cid_beta):
        for yr in (2005, 2006, 2007, 2008, 2009):
            for cat_name in other_categories:
                cat_id = _get_id(cur, "rental_categories", "name", cat_name)
                amt = round(random.uniform(-10.0, 300.0), 1)
                distractors.append((company_id, cat_id, yr, amt))

    # ---------------------------------------------------------------------
    # 3. Bulk insert everything
    # ---------------------------------------------------------------------
    to_insert = real_data + distractors
    insert_sql = (
        "INSERT INTO rental_expenses (company_id, category_id, year_id, amount) "
        "VALUES (?,?,(SELECT id FROM years WHERE year = ?),?);"
    )
    cur.executemany(insert_sql, to_insert)
    conn.commit()

    # ---------------------------------------------------------------------
    # 4. Add a few irrelevant notes rows for extra distraction
    # ---------------------------------------------------------------------
    cur.execute("SELECT id FROM rental_expenses WHERE amount < 0 LIMIT 5;")
    for (exp_id,) in cur.fetchall():
        cur.execute(
            "INSERT INTO rental_expense_notes(expense_id, note) VALUES (?, ?);",
            (exp_id, "Adjustment due to accounting change"),
        )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(db_path: str = DEFAULT_DB_PATH):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        reset_schema(conn)
        create_schema(conn)
        seed_dimension_tables(conn)
        seed_fact_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database (fixed version).")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help=f"Path to the SQLite DB file (default: {DEFAULT_DB_PATH})",
    )
    args = parser.parse_args()
    main(args.output)
