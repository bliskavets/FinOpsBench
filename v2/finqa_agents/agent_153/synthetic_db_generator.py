import argparse
import sqlite3
import os

def create_database(db_path: str):
    """Create a minimal SQLite database that stores the yearly net provision for
    interest and penalties (in millions) that is required to answer the task.
    The schema purposefully remains very small for the initial environment – it
    will be expanded later in the augmented version.
    """

    # If the file already exists, delete it to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single table sufficient for the basic environment
    cur.execute(
        """
        CREATE TABLE interest_penalty_provisions (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            period_end_date   TEXT    NOT NULL,   -- Stored as ISO date string, e.g. "2017-12-31"
            provision_million REAL    NOT NULL    -- Provision amount in millions of dollars
        );
        """
    )

    # Insert only the rows that are strictly required to compute the answer
    rows = [
        ("2015-12-31", 20.0),
        ("2016-12-31", 34.0),
        ("2017-12-31", 38.0),
    ]
    cur.executemany(
        "INSERT INTO interest_penalty_provisions (period_end_date, provision_million) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
