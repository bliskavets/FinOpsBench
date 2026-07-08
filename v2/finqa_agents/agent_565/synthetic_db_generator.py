import argparse
import sqlite3
from pathlib import Path


def create_tables(cur):
    # Single table holding sales (in millions USD unless noted otherwise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_sales (
            segment TEXT NOT NULL,
            year    INTEGER NOT NULL,
            sales_million REAL NOT NULL,
            PRIMARY KEY (segment, year)
        );
        """
    )


def populate_initial_data(cur):
    # Minimal yet sufficient data to answer the question plus a few distractors
    rows = [
        ("Total Consumer Packaging", 2015, 2940.0),  # from table (in millions USD)
        ("North American Consumer Packaging", 2015, 1900.0),  # 1.9 billion -> 1900 million
        # Some extra rows to make the DB look more realistic (not required for answer)
        ("European Consumer Packaging", 2015, 319.0),
        ("Asian Consumer Packaging",   2015, 682.0),
        ("Total Consumer Packaging", 2014, 3403.0),
        ("North American Consumer Packaging", 2014, 2000.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO segment_sales (segment, year, sales_million) VALUES (?,?,?);",
        rows,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for consumer packaging scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove old DB if present to start fresh
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_initial_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
