import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic database generator for the initial (non-augmented) environment.
# It stores only the data strictly required to compute the percentage increase in
# Cadence’s goodwill balance from fiscal-year end 2016 to fiscal-year end 2017.
# --------------------------------------------------------------------------------------

INIT_ROWS = [
    # year, statement_date, balance in thousands USD
    (2016, "2016-12-31", 572_764),
    (2017, "2017-12-30", 666_009),
]


def build_db(db_path: Path):
    """Create the SQLite database and populate it with the minimal dataset."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Drop table if it exists to allow repeatable runs
        cur.execute("DROP TABLE IF EXISTS goodwill_balances")
        # Create table
        cur.execute(
            """
            CREATE TABLE goodwill_balances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                statement_date TEXT NOT NULL,
                balance_thousands REAL NOT NULL
            )
            """
        )
        # Insert the rows
        cur.executemany(
            "INSERT INTO goodwill_balances (year, statement_date, balance_thousands) VALUES (?, ?, ?)",
            INIT_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
