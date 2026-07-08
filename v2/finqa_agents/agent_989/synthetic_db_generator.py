import argparse
import sqlite3
from pathlib import Path

# Hard-coded synthetic snapshot of Accumulated Other Comprehensive Earnings (Loss)
# (amounts are in millions of US dollars).  Only the information that is needed
# to answer the target question is strictly required, but we also add a few
# distractor rows so that the DB looks more realistic.
YEARS_AND_VALUES = [
    # year ,  aoce (millions)
    (2003, 25.0),          # extra – not referenced in the question
    (2004, 33.2),          # matches source table
    (2005, -100.7),        # matches source table
    (2006, -29.5),         # needed
    (2007, 106.9),         # needed
    (2008, 120.4),         # extra
    (2009, 80.1),          # extra
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A minimal schema sufficient for the task.  Additional columns can be added
    # later in the augmented generator to increase complexity.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aoce_history (
            year INTEGER PRIMARY KEY,
            value_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO aoce_history (year, value_millions) VALUES (?, ?);",
        YEARS_AND_VALUES,
    )
    conn.commit()


def generate_database(output_path: str):
    db_path = Path(output_path)
    if db_path.exists():
        db_path.unlink()  # overwrite existing file for idempotency

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
