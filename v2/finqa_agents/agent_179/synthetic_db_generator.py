import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# Synthetic database generator (minimal version)
# ---------------------------------------------------------------------------
# The purpose of this script is to create the smallest possible SQLite schema
# that still contains every piece of information required to compute the
# annual compensation expense for the 2017 restricted stock / RSU grants.
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS grant_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grant_year INTEGER NOT NULL,
    grant_category TEXT NOT NULL,               -- e.g. 'restricted_stock_and_rsu'
    fair_value_million REAL NOT NULL,           -- total fair value of the grant in millions
    vesting_low_years INTEGER NOT NULL,         -- lower bound of vesting period (years)
    vesting_high_years INTEGER NOT NULL         -- upper bound of vesting period (years)
);
"""

DATA_ROWS = [
    # Only the single row required to solve the target question.
    # Our environment will be augmented later with distracting rows.
    {
        "grant_year": 2017,
        "grant_category": "restricted_stock_and_rsu",
        "fair_value_million": 58.7,
        "vesting_low_years": 2,
        "vesting_high_years": 4,
    }
]


def build_db(output_path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Create the SQLite database
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Populate data
    insert_sql = """
    INSERT INTO grant_info (grant_year, grant_category, fair_value_million, vesting_low_years, vesting_high_years)
    VALUES (:grant_year, :grant_category, :fair_value_million, :vesting_low_years, :vesting_high_years);
    """
    cur.executemany(insert_sql, DATA_ROWS)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for restricted stock grant scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()