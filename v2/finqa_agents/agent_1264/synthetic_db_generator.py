import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database containing only the data points required to
    answer the question about Goldman Sachs’ 2017 equity-related revenues.
    """
    # If the DB already exists, remove it so that generation is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table with net revenues in equity securities by year (in billions USD)
    cur.execute(
        """
        CREATE TABLE equity_revenues (
            year INTEGER PRIMARY KEY,
            revenue_billion REAL
        );
        """
    )

    # Table with net gains from private equities by year (in billions USD)
    cur.execute(
        """
        CREATE TABLE private_equity_gains (
            year INTEGER PRIMARY KEY,
            gain_billion REAL
        );
        """
    )

    # Insert the minimal set of rows required for the task.
    # 2017 values (the only year actually needed for the final answer)
    cur.execute(
        "INSERT INTO equity_revenues (year, revenue_billion) VALUES (?, ?);",
        (2017, 4.58),
    )
    cur.execute(
        "INSERT INTO private_equity_gains (year, gain_billion) VALUES (?, ?);",
        (2017, 3.82),
    )

    # A couple of distractor rows for other years to make look-ups a bit less trivial
    cur.executemany(
        "INSERT INTO equity_revenues (year, revenue_billion) VALUES (?, ?);",
        [
            (2016, 2.57),
            (2015, 3.78),
        ],
    )
    cur.executemany(
        "INSERT INTO private_equity_gains (year, gain_billion) VALUES (?, ?);",
        [
            (2016, 2.17),
            (2015, 3.29),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for GS question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
