import argparse
import sqlite3
from pathlib import Path

# Raw numeric data extracted from the disclosure (amounts already in thousands)
DATA = [
    # year, plan_name, amount_thousands
    (2017, "pension plan", 3856),
    (2017, "health plan", 11426),
    (2017, "other plans", 1463),
    (2017, "total plan contributions", 16745),

    (2016, "pension plan", 3979),
    (2016, "health plan", 11530),
    (2016, "other plans", 1583),
    (2016, "total plan contributions", 17092),

    (2015, "pension plan", 2732),
    (2015, "health plan", 8736),
    (2015, "other plans", 5716),
    (2015, "total plan contributions", 17184),
]

def build_database(db_path: Path):
    """Create an SQLite DB with a single table that captures multi-employer plan contributions."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS plan_contributions")

    # Table schema
    cur.execute(
        """
        CREATE TABLE plan_contributions (
            year INTEGER NOT NULL,
            plan_name TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (year, plan_name)
        )
        """
    )

    # Insert all rows
    cur.executemany(
        "INSERT INTO plan_contributions (year, plan_name, amount_thousands) VALUES (?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the disclosure scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
