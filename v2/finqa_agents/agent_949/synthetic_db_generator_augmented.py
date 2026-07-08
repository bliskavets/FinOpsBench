import argparse
import random
import sqlite3
from pathlib import Path


def activate_foreign_keys(conn: sqlite3.Connection):
    conn.execute("PRAGMA foreign_keys = ON;")


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimensional table for year labels (keeps numeric flag so we can quickly filter)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT UNIQUE NOT NULL,
            is_numeric INTEGER NOT NULL CHECK (is_numeric IN (0,1))
        );
        """
    )

    # Category dimension – allows us to store many different obligations or debt types
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact table linking year + category to an amount (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            obligation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(year_id) REFERENCES years(year_id),
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert categories – the "debt_maturity" category is the one actually used for the answer
    categories = [
        ("debt_maturity",),
        ("lease_obligations",),
        ("interest_payments",),
        ("asset_retirement",),
    ]
    cur.executemany("INSERT OR IGNORE INTO categories (category_name) VALUES (?)", categories)

    # Years 2010-2030 plus two special labels
    for y in range(2010, 2031):
        cur.execute(
            "INSERT OR IGNORE INTO years (year_label, is_numeric) VALUES (?, 1)",
            (str(y),),
        )

    # Non-numeric labels
    cur.execute(
        "INSERT OR IGNORE INTO years (year_label, is_numeric) VALUES ('thereafter', 0)"
    )
    cur.execute(
        "INSERT OR IGNORE INTO years (year_label, is_numeric) VALUES ('total', 0)"
    )

    conn.commit()


def get_category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT category_id FROM categories WHERE category_name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category '{name}' missing from DB")
    return row[0]


def get_year_id(conn: sqlite3.Connection, label: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM years WHERE year_label = ?", (label,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Year '{label}' missing from DB")
    return row[0]


def populate_obligations(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper ids
    debt_cat = get_category_id(conn, "debt_maturity")
    lease_cat = get_category_id(conn, "lease_obligations")
    interest_cat = get_category_id(conn, "interest_payments")
    retire_cat = get_category_id(conn, "asset_retirement")

    # True data for debt maturities that matter
    true_debt_data = {
        "2016": 976,
        "2017": 2014,
        "2018": 875,
        "2019": 1100,
        "2020": 414,
        "thereafter": 9763,
        "total": 13128,
    }

    # Insert true debt_maturity records
    for year_label, amount in true_debt_data.items():
        year_id = get_year_id(conn, year_label)
        cur.execute(
            "INSERT INTO obligations (year_id, category_id, amount_millions) VALUES (?,?,?)",
            (year_id, debt_cat, amount),
        )

    # Add decoy / noise obligations for other categories and years
    random.seed(42)
    numeric_year_labels = [str(y) for y in range(2010, 2031)]
    for y_label in numeric_year_labels:
        year_id = get_year_id(conn, y_label)
        # Skip if already inserted as true debt data (to keep unique year+category)
        if y_label in true_debt_data:
            # We still add noise for other categories
            pass
        for cat_id in (lease_cat, interest_cat, retire_cat):
            amount = random.randint(50, 3000)  # random noise
            cur.execute(
                "INSERT INTO obligations (year_id, category_id, amount_millions) VALUES (?,?,?)",
                (year_id, cat_id, amount),
            )

    # Noise entries for non-numeric years as well (lease obligations)
    for special in ("thereafter", "total"):
        year_id = get_year_id(conn, special)
        amount = random.randint(500, 10000)
        cur.execute(
            "INSERT INTO obligations (year_id, category_id, amount_millions) VALUES (?,?,?)",
            (year_id, lease_cat, amount),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with extra noise and dimensional model."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file path to create.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        activate_foreign_keys(conn)
        create_tables(conn)
        populate_reference_tables(conn)
        populate_obligations(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
