import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create and populate synthetic finance database with purchase commitments."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency during testing
    cur.execute("DROP TABLE IF EXISTS purchase_commitments")

    # Simple schema: one row per commitment bucket (year or thereafter / total)
    cur.execute(
        """
        CREATE TABLE purchase_commitments (
            bucket TEXT PRIMARY KEY,   -- e.g. '2016', 'thereafter', 'total'
            amount REAL               -- dollar amount in millions
        )
        """
    )

    # Data derived from the scenario description
    data = [
        ("2016", 95.3),
        ("2017", 60.3),
        ("2018", 28.0),
        ("2019", 28.0),
        ("2020", 23.4),
        ("thereafter", 77.0),
        ("total", 312.0),
    ]

    cur.executemany("INSERT INTO purchase_commitments(bucket, amount) VALUES (?, ?)", data)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for purchase commitments question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()