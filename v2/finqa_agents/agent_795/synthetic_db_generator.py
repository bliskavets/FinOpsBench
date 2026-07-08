import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create an SQLite database containing basic share-count information.

    This *minimal* database is sufficient to answer the question
    "In 2012 what was the percentage increase in the number of shares outstanding?".
    More tables and data will be added in the augmented generator.
    """

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect to SQLite (will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS shares_summary")

    # Create a very small schema: year_end (TEXT) and shares_outstanding (INTEGER)
    cur.execute(
        """
        CREATE TABLE shares_summary (
            year_end TEXT PRIMARY KEY,
            shares_outstanding INTEGER NOT NULL
        )
        """
    )

    # Insert the two rows we need (values taken from the scenario’s table)
    data = [
        ("2011-12-31", 1432610),  # Outstanding at December 31, 2011
        ("2012-12-31", 1913527),  # Outstanding at December 31, 2012
    ]
    cur.executemany("INSERT INTO shares_summary VALUES (?, ?)", data)

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
