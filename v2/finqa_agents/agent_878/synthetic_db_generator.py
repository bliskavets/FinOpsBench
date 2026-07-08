import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal synthetic finance database that stores yearly advertising costs.

    The schema is intentionally simple at this stage – it will be enriched in the
    augmented version.  We only insert the data that are **actually** required to
    compute the answer for the current task (average advertising costs for 2015–2013).
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists so that re-running the generator starts clean
    cur.execute("DROP TABLE IF EXISTS advertising_costs")

    # Create a very small schema
    cur.execute(
        """
        CREATE TABLE advertising_costs (
            year INTEGER PRIMARY KEY,
            cost_millions INTEGER -- cost expressed in millions of USD
        )
        """
    )

    # Insert the three years of data
    rows = [
        (2015, 324),
        (2014, 297),
        (2013, 235),
    ]
    cur.executemany("INSERT INTO advertising_costs (year, cost_millions) VALUES (?, ?)", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
