import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a small SQLite database that stores quarterly and yearly dividend
    per-share information for Lockheed Martin (symbol LMT). The schema is kept
    intentionally simple for the initial environment – it will be expanded in
    the augmented stage.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that reruns overwrite the DB cleanly
    cur.execute("DROP TABLE IF EXISTS dividends")

    # Basic schema: one row per company / year / period (quarter or YEAR total)
    cur.execute(
        """
        CREATE TABLE dividends (
            company_symbol TEXT NOT NULL,
            year INTEGER NOT NULL,
            period TEXT NOT NULL,   -- 'Q1', 'Q2', 'Q3', 'Q4', or 'YEAR'
            dividend_per_share REAL NOT NULL,
            PRIMARY KEY (company_symbol, year, period)
        )
        """
    )

    # Populate with the numbers taken from the scenario table
    data_rows = [
        ("LMT", 2018, "Q1", 2.00),
        ("LMT", 2018, "Q2", 2.00),
        ("LMT", 2018, "Q3", 2.00),
        ("LMT", 2018, "Q4", 2.20),
        ("LMT", 2018, "YEAR", 8.20),
        ("LMT", 2017, "Q1", 1.82),
        ("LMT", 2017, "Q2", 1.82),
        ("LMT", 2017, "Q3", 1.82),
        ("LMT", 2017, "Q4", 2.00),
        ("LMT", 2017, "YEAR", 7.46),
    ]

    cur.executemany(
        "INSERT INTO dividends (company_symbol, year, period, dividend_per_share) VALUES (?, ?, ?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database containing dividend data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(output_path)