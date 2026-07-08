import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a very small SQLite database containing only the data that is
    strictly necessary to answer the current question.

    Table: award_fair_value_vested
        year                INTEGER PRIMARY KEY
        fair_value_million  REAL    -- total fair value vested during that year
    """

    # Remove pre-existing database so that reruns start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Schema definition
    cur.execute(
        """
        CREATE TABLE award_fair_value_vested (
            year                INTEGER PRIMARY KEY,
            fair_value_million  REAL NOT NULL
        )
        """
    )

    # Data insertion – numbers taken from the narrative
    rows = [
        (2011, 52.0),  # included for completeness but not needed for the final answer
        (2012, 55.0),
        (2013, 63.0),
    ]
    cur.executemany("INSERT INTO award_fair_value_vested VALUES (?, ?)", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be created")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
