import argparse
import os
import random
import sqlite3
from pathlib import Path


###########################################################################
# Synthetic *augmented* DB generator                                       #
# ----------------------------------------------------------------------- #
# Compared with the minimal DB created in `synthetic_db_generator.py`,     #
# this script generates a richer schema with additional tables and noisy   #
# (distractor) data to make the environment harder for an agentic model.   #
###########################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (and return) a connection to a SQLite DB, ensuring directory exists."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def init_schema(conn: sqlite3.Connection):
    """Create tables for years, categories, balances and movements."""
    cur = conn.cursor()

    # Drop old tables in case we regenerate
    cur.executescript(
        """
        DROP TABLE IF EXISTS share_movements;
        DROP TABLE IF EXISTS share_balances;
        DROP TABLE IF EXISTS share_categories;
        DROP TABLE IF EXISTS calendar_years;
        """
    )

    # Calendar years
    cur.execute(
        """
        CREATE TABLE calendar_years (
            year INTEGER PRIMARY KEY,
            label TEXT NOT NULL
        )
        """
    )

    # Categories of shares
    cur.execute(
        """
        CREATE TABLE share_categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL,
            category_type TEXT
        )
        """
    )

    # End-of-year balances (thousands of shares)
    cur.execute(
        """
        CREATE TABLE share_balances (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            end_balance_thousands INTEGER NOT NULL,
            reported_date TEXT NOT NULL,
            FOREIGN KEY(year) REFERENCES calendar_years(year),
            FOREIGN KEY(category_id) REFERENCES share_categories(category_id)
        )
        """
    )

    # Optional extra table with monthly movements (noise, not required)
    cur.execute(
        """
        CREATE TABLE share_movements (
            id INTEGER PRIMARY KEY,
            movement_month TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            granted_thousands INTEGER,
            vested_thousands INTEGER,
            forfeited_thousands INTEGER,
            FOREIGN KEY(category_id) REFERENCES share_categories(category_id)
        )
        """
    )
    conn.commit()


def populate_reference_data(conn: sqlite3.Connection):
    """Insert a calendar years dimension (2010-2016)."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO calendar_years(year, label) VALUES(?, ?)",
        [(y, f"CY{y}") for y in range(2010, 2017)],
    )

    # Core categories we will use + distractors
    categories = [
        (1, "nonvested incentive/performance unit shares", "equity_comp"),
        (2, "nonvested restricted stock/share units", "equity_comp"),
        (3, "options outstanding", "options"),
        (4, "treasury stock", "treasury"),
        (5, "espp subscribed shares", "employee_plan"),
    ]
    cur.executemany(
        "INSERT INTO share_categories(category_id, category_name, category_type) VALUES(?, ?, ?)",
        categories,
    )
    conn.commit()


def insert_balances(conn: sqlite3.Connection):
    """Populate yearly balances for each category.

    Only the true category (ID=1) for 2013 & 2014 carries the audited numbers
    (1,647 and 1,837 respectively). All other entries are randomised to add
    noise.
    """
    random.seed(42)
    cur = conn.cursor()

    # Helper to add a single balance row
    def add(cat_id: int, year: int, value: int):
        cur.execute(
            "INSERT INTO share_balances(year, category_id, end_balance_thousands, reported_date) "
            "VALUES(?, ?, ?, ?)",
            (year, cat_id, value, f"{year}-12-31"),
        )

    # Populate for each category 2010-2016.
    for cat_id in range(1, 6):
        for yr in range(2010, 2017):
            if cat_id == 1 and yr in (2013, 2014):
                # Insert the audited numbers
                true_val = 1647 if yr == 2013 else 1837
                add(cat_id, yr, true_val)
            else:
                # Random noise: 500-5000 range
                noise_val = random.randint(500, 5000)
                add(cat_id, yr, noise_val)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with multiple tables and noise.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB file.",
    )
    args = parser.parse_args()

    # If a DB already exists, remove it so our run is idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_reference_data(conn)
        insert_balances(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
