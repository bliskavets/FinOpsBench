import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal SQLite database that contains just enough
information to answer the question:

    "What portion of the total statutory surplus is related to property and
     casualty insurance subsidiaries in 2014?"

The single table, statutory_surplus, stores annual surplus values for different
business segments and an aggregate total.  Only the rows that are required to
compute the requested 2014 percentage (plus their 2013 counterparts to make the
data look realistic) are inserted.

Table: statutory_surplus
--------------------------------------------------------------
| id (INTEGER PK) | year (INTEGER) | category (TEXT) | amount |
--------------------------------------------------------------
"""

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS statutory_surplus (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL
);
"""

# Rows to insert.  Amounts are taken directly from the scenario description.
ROWS = [
    # 2014 figures
    (2014, "u.s. life insurance subsidiaries", 7157),
    (2014, "property and casualty insurance subsidiaries", 8069),
    (2014, "total", 15226),

    # 2013 figures (included for completeness)
    (2013, "u.s. life insurance subsidiaries", 6639),
    (2013, "property and casualty insurance subsidiaries", 8022),
    (2013, "total", 14661),
]

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(CREATE_TABLE_SQL)
    cur.executemany(
        "INSERT INTO statutory_surplus (year, category, amount) VALUES (?, ?, ?)",
        ROWS,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
