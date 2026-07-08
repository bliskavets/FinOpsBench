import argparse
import sqlite3
from pathlib import Path

# Data extracted from the table in the scenario
data_rows = [
    ("2018", 17188),
    ("2019", 17188),
    ("2020", 17188),
    ("2021", 17188),
    ("2022", 17188),
    ("years thereafter", 240625),
    ("total", 326565),
    ("less : amount representing interest", 292209),
    ("present value of net minimum lease payments", 34356),
]

def create_db(db_path: Path):
    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a single table that mirrors the source table necessary for the task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_minimum_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL UNIQUE,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Clear any existing rows (makes the generator idempotent)
    cur.execute("DELETE FROM lease_minimum_payments;")

    # Insert rows
    cur.executemany(
        "INSERT INTO lease_minimum_payments (label, amount_thousands) VALUES (?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()