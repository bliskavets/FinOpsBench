import sqlite3
import argparse
import os


def create_database(db_path: str):
    """Create a tiny synthetic finance database that holds transportation and
    storage costs (in millions of dollars) for several fiscal years.
    This information is sufficient – when combined with the proper tools –
    to compute the answer to the question about the total cost for 2017-2015.
    """

    # Ensure directory for DB exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single table we need for the initial environment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transportation_storage_costs (
            year INTEGER PRIMARY KEY,
            cost_million REAL NOT NULL
        );
        """
    )

    # Insert the minimal rows required to answer the question
    data = [
        (2015, 137.7),
        (2016, 135.1),
        (2017, 140.5),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO transportation_storage_costs (year, cost_million) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()

    create_database(args.output)
