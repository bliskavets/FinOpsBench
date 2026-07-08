import argparse
import sqlite3
from pathlib import Path

# Data extracted from the scenario for 2003 (amounts are already cleaned)
REVENUE_DATA_2003 = [
    ("treasury services", 2003, 1927.0),
    ("investor services", 2003, 1449.0),
    ("institutional trust services", 2003, 928.0),
    ("other", 2003, -312.0),
    ("total treasury & securities services", 2003, 3992.0),
]

# Extra 2002 data – not strictly required for the answer but useful for realism
REVENUE_DATA_2002 = [
    ("treasury services", 2002, 1818.0),
    ("investor services", 2002, 1513.0),
    ("institutional trust services", 2002, 864.0),
    ("other", 2002, -303.0),
    ("total treasury & securities services", 2002, 3892.0),
]


def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    # Remove existing database if it exists to start fresh
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table structure
    cur.execute(
        """
        CREATE TABLE operating_revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO operating_revenue (segment, year, amount_millions) VALUES (?, ?, ?);",
        REVENUE_DATA_2003 + REVENUE_DATA_2002,
    )

    conn.commit()
    conn.close()


def main(output_path: str):
    db_path = Path(output_path)
    create_database(db_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance database for the JPMorgan Chase scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()
    main(args.output)
