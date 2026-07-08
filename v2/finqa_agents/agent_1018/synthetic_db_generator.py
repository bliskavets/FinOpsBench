import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database containing discount rates necessary to
    answer the question about the change in the weighted-average pension
    discount rate between 2010 and 2011.
    """
    # Remove existing db to avoid conflicts during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table stores discount rates by year and plan type (e.g., pension or OPEB)
    cur.execute(
        """
        CREATE TABLE discount_rates (
            year INTEGER NOT NULL,
            plan_type TEXT NOT NULL,
            rate_percent REAL NOT NULL,
            PRIMARY KEY (year, plan_type)
        );
        """
    )

    # Insert the specific rates referenced in the scenario
    data = [
        (2010, "pension", 5.84),
        (2011, "pension", 5.23),
        # Additional rows that are *not* required for the immediate question
        # but help keep the schema realistic.
        (2010, "other_postretirement", 5.58),
        (2011, "other_postretirement", 4.94),
    ]
    cur.executemany("INSERT INTO discount_rates VALUES (?,?,?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
