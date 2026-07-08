import argparse
import sqlite3
from pathlib import Path


def generate_synthetic_finance_db(db_path: str):
    """Create a minimal SQLite database that contains the information
    required to answer the question about rental expense vs. gross cost (2015).
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Table for operating-lease rental expenses
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_lease_expenses (
            year INTEGER PRIMARY KEY,
            expense REAL               -- dollar amount in millions
        );
        """
    )

    # Populate with a few years of data (only 2015 is needed, but we add
    # surrounding years to avoid making the answer trivial).
    cur.executemany(
        "INSERT OR REPLACE INTO operating_lease_expenses (year, expense) VALUES (?, ?);",
        [
            (2013, 23.0),
            (2014, 22.0),
            (2015, 21.0),   # <-- figure needed for the answer
            (2016, 20.0),
        ],
    )

    # ------------------------------------------------------------------
    # 2. Table for capital-lease assets (gross cost of facilities funded)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_lease_assets (
            year INTEGER PRIMARY KEY,
            gross_cost REAL            -- dollar amount in millions
        );
        """
    )

    cur.executemany(
        "INSERT OR REPLACE INTO capital_lease_assets (year, gross_cost) VALUES (?, ?);",
        [
            (2014, 157.0),
            (2015, 156.0),   # <-- figure needed for the answer
            (2016, 155.0),
        ],
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite database for testing agents."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_synthetic_finance_db(args.output)
