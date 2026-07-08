import argparse
import sqlite3
from pathlib import Path


def create_synthetic_finance_db(db_path: str):
    """Create a minimal SQLite database containing Days Sales Outstanding (DSO) values
    for fiscal years 2005 and 2006. These figures are sufficient for computing the
    year-over-year change requested in the scenario question.
    """

    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table is enough for the initial (non-augmented) environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dso (
            fiscal_year INTEGER PRIMARY KEY,
            dso_days   INTEGER NOT NULL
        );
        """
    )

    # Clear any existing rows to keep the generator idempotent.
    cur.execute("DELETE FROM dso;")

    # Insert the figures pulled from the narrative
    dso_rows = [
        (2005, 36),  # DSO at Oct-31-2005 was 36 days
        (2006, 39)   # DSO at Oct-31-2006 was 39 days
    ]
    cur.executemany("INSERT INTO dso (fiscal_year, dso_days) VALUES (?, ?);", dso_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db with minimal tables for the DSO task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()