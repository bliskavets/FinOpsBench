import argparse
import sqlite3
from pathlib import Path

# Numerical data taken from the scenario table.  All amounts are in millions of USD.
DATA = [
    # year, revenues, operating_income, net_income, current_assets, noncurrent_assets,
    # current_liabilities, noncurrent_liabilities, stockholders_equity
    (2000, 6241, 1989, 859, 2423, 13080, 3370, 5927, 6206),
    (1999, 5960, 1839, 62, 2259, 15359, 3637, 7536, 6445),
    (1998, 8091, 2079, 1146, 2712, 19025, 4809, 7356, 9572),
]

def create_db(db_path: Path):
    """Create the SQLite database and populate it with the synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so that re-running the script recreates a clean DB
    cur.execute("DROP TABLE IF EXISTS equity_method_summaries")

    cur.execute(
        """
        CREATE TABLE equity_method_summaries (
            year INTEGER PRIMARY KEY,
            revenues REAL,
            operating_income REAL,
            net_income REAL,
            current_assets REAL,
            noncurrent_assets REAL,
            current_liabilities REAL,
            noncurrent_liabilities REAL,
            stockholders_equity REAL
        )
        """
    )

    cur.executemany(
        """
        INSERT INTO equity_method_summaries (
            year, revenues, operating_income, net_income,
            current_assets, noncurrent_assets,
            current_liabilities, noncurrent_liabilities,
            stockholders_equity
        ) VALUES (?,?,?,?,?,?,?,?,?)
        """, DATA
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
