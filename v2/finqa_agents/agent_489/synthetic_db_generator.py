import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a tiny synthetic finance database sufficient for answering the
    unfunded-commitment reserve question for 2008 and 2007.
    The schema purposefully stays minimal at this stage – we will augment it
    later in *synthetic_db_generator_augmented.py*.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop the table if it already exists so the script is idempotent
        cur.execute("DROP TABLE IF EXISTS unfunded_commitment_reserve")

        # Simple schema: year -> reserve amount in millions
        cur.execute(
            """
            CREATE TABLE unfunded_commitment_reserve (
                year INTEGER PRIMARY KEY,
                reserve_millions INTEGER NOT NULL
            );
            """
        )

        # Insert just the rows that are strictly necessary to compute the answer
        data = [
            (2008, 195),
            (2007, 95),
        ]
        cur.executemany(
            "INSERT INTO unfunded_commitment_reserve (year, reserve_millions) VALUES (?, ?)",
            data,
        )

        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite DB with minimal schema for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
