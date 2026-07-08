import argparse
import sqlite3

# ----------------------------------------------------------------------------
# synthetic_db_generator.py
# ----------------------------------------------------------------------------
# This script creates a tiny SQLite database that models the contractual
# obligations table found in the scenario description.  Only the information
# needed to solve the task ( plus some extra distraction rows ) is stored.
# ----------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS contractual_obligations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obligation_type TEXT NOT NULL,       -- e.g., 'lease obligations'
    total REAL NOT NULL,                 -- dollar amount in millions
    less_than_1_year REAL,               -- optional detail columns (not needed for answer)
    one_to_three_years REAL,
    three_to_five_years REAL,
    after_five_years REAL
);
"""

DATA = [
    # (obligation_type, total, <time-bucket columns ...>)
    ("long-term debt",      3531.4, 15.4,   521.6, 751.8, 2242.6),
    ("lease obligations",    514.9, 89.2,   148.1, 106.9, 170.7),
    ("purchase obligations", 1199.6, 1078.6, 104.0, 16.3,   0.7),
    # We repeat the grand total line as it appears in the source table.
    ("total",               5245.9, 1183.2, 773.7, 875.0, 2414.0),
    # A couple of irrelevant (distractor) rows to slightly complicate the DB
    ("interest payments",     800.0, 300.0, 200.0, 150.0, 150.0),
    ("maintenance capex",     120.0,  40.0,  40.0,  30.0,  10.0),
]


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Clear table if exists ( idempotent run )
    cur.execute("DELETE FROM contractual_obligations")

    # Insert rows
    cur.executemany(
        """
        INSERT INTO contractual_obligations (
            obligation_type, total, less_than_1_year, one_to_three_years,
            three_to_five_years, after_five_years
        ) VALUES (?,?,?,?,?,?)
        """,
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
