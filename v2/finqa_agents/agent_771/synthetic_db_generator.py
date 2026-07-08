import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a minimal SQLite database with the data required to answer the
    expected-volatility question.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # 1. Create a simple table to hold expected-volatility figures
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS expected_volatility (
                year INTEGER PRIMARY KEY,
                volatility REAL  -- store as a plain percentage number, e.g. 28.7 for 28.7 %
            )
            """
        )

        # 2. Insert the three years that appear in the disclosure
        rows = [
            (2008, 27.3),
            (2009, 28.7),
            (2010, 28.6),
        ]
        cur.executemany(
            "INSERT OR REPLACE INTO expected_volatility (year, volatility) VALUES (?, ?)",
            rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
