import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a tiny synthetic finance database sufficient for the task.

    Tables
    -------
    incentive_plans
        plan_name           TEXT  PRIMARY KEY
        shares_available    INTEGER  (irrelevant for the question but mirrors disclosure)
        shares_outstanding  INTEGER  (needed to compute the requested percentage)
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so that the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS incentive_plans")

    cur.execute(
        """
        CREATE TABLE incentive_plans (
            plan_name TEXT PRIMARY KEY,
            shares_available INTEGER,
            shares_outstanding INTEGER
        )
        """
    )

    # Data based on the scenario's table
    data = [
        (
            "2009 global incentive plan",
            2_322_450,  # shares available for awards (not used in calculations)
            2_530_454,  # shares subject to outstanding awards
        ),
        (
            "2004 stock incentive plan",
            None,       # shares available not provided in the original snippet
            5_923_147,  # shares subject to outstanding awards
        ),
    ]

    cur.executemany(
        "INSERT INTO incentive_plans (plan_name, shares_available, shares_outstanding) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
