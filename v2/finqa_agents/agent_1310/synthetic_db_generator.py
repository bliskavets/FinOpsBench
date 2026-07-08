import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create a minimal SQLite DB containing asbestos case counts for 2009 and 2010."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS asbestos_cases;")

    # Create the table for storing yearly case counts
    cur.execute(
        """
        CREATE TABLE asbestos_cases (
            year INTEGER PRIMARY KEY,
            case_count INTEGER NOT NULL
        );
        """
    )

    # Insert the relevant rows
    asbestos_data = [
        (2008, 550),   # an extra row not strictly needed but makes DB look realistic
        (2009, 526),
        (2010, 499)
    ]

    cur.executemany("INSERT INTO asbestos_cases (year, case_count) VALUES (?, ?);", asbestos_data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_db(args.output)