import argparse
import os
import sqlite3


def generate_db(db_path: str):
    """Create a SQLite database with the minimal schema necessary
    to answer the question about the percent change in debt-to-capital
    between 2012 and 2013.
    """
    # Remove any pre-existing database to guarantee a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema: only what is required for the task at hand.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE capital_ratios (
            ratio_name   TEXT NOT NULL,
            year         INTEGER NOT NULL,
            ratio_value  REAL NOT NULL,
            PRIMARY KEY (ratio_name, year)
        );
        """
    )

    # ------------------------------------------------------------------
    # Data insertion.
    # We insert the two values that are necessary for the computation.
    # 2012  -> 58.70  (debt-to-capital)
    # 2013  -> 57.89  (debt-to-capital)
    # ------------------------------------------------------------------
    data = [
        ("debt_to_capital", 2012, 58.70),
        ("debt_to_capital", 2013, 57.89),
    ]
    cur.executemany(
        "INSERT INTO capital_ratios (ratio_name, year, ratio_value) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite file will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)
