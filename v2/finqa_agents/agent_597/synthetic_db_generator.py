import argparse
import sqlite3
from pathlib import Path

# Data derived from the scenario.  Amounts are in millions.
MATURITIES = [
    ("2016", 2266.0),
    ("2017", 1598.0),
    ("2018", 2134.0),
    ("2019", 3378.0),
    ("2020", 3587.0),
    ("2021 and thereafter", 7844.0),
    ("total", 20807.0),
]

def build_database(db_path: Path):
    """Create an SQLite database and populate it with the maturities table."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency.
    cur.execute("DROP TABLE IF EXISTS maturities")

    # Single table that is sufficient to answer the question.
    cur.execute(
        """
        CREATE TABLE maturities (
            year_label TEXT PRIMARY KEY,
            amount REAL NOT NULL -- amounts are in millions
        )
        """
    )

    cur.executemany("INSERT INTO maturities (year_label, amount) VALUES (?, ?)", MATURITIES)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
