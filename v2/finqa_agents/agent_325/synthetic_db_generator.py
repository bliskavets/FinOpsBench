import argparse
import sqlite3
import os

"""
Synthetic Finance DB Generator
This script creates a very small sqlite database that stores the values that are
necessary to answer the question:
    "by what percentage did effects of foreign operations including foreign tax credits increase from 2004 to 2006?"

The database contains a single table `tax_effects` with the columns:
    id          – autoincrement primary key
    year        – integer, e.g. 2004
    effect_type – text key identifying the row (e.g. 'effects_foreign_ops_tax_credits')
    value       – real, numeric value of the effect for the corresponding year

Only a minimal set of rows that are required for the task (plus a few distractors
for realism) are inserted.
"""

def create_connection(db_path: str):
    # Ensure parent directory exists (important when the user passes nested paths)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)

def initialize_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tax_effects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            effect_type TEXT NOT NULL,
            value REAL NOT NULL,
            UNIQUE(year, effect_type)
        );
    """)
    conn.commit()

def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the actual data needed for the task
    data_rows = [
        # effect_type, year, value
        ("effects_foreign_ops_tax_credits", 2004, 0.5),
        ("effects_foreign_ops_tax_credits", 2005, -0.8),
        ("effects_foreign_ops_tax_credits", 2006, 9.9),

        # A few irrelevant rows to make the DB look more realistic
        ("statutory_us_income_tax_rate", 2004, 35.0),
        ("statutory_us_income_tax_rate", 2005, 35.0),
        ("statutory_us_income_tax_rate", 2006, 35.0),
        ("state_local_income_taxes", 2004, 1.6),
        ("state_local_income_taxes", 2005, 2.5),
        ("state_local_income_taxes", 2006, 1.9),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO tax_effects (effect_type, year, value) VALUES (?, ?, ?)",
        data_rows,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    initialize_schema(conn)
    seed_data(conn)
    conn.close()

    print(f"Synthetic finance database created at: {args.output}")

if __name__ == "__main__":
    main()