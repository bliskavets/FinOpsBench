import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a minimal SQLite DB containing outstanding stock option balances
    for specific fiscal years. Only information necessary to answer the task
    (percentage change 2005→2008) is stored.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS outstanding_options (
            year INTEGER PRIMARY KEY,
            options_outstanding INTEGER NOT NULL
        );
        """
    )

    # Populate with the figures extracted from the scenario table
    data = [
        (2005, 12_643_761),  # options outstanding December 31, 2005
        (2008, 9_923_563),   # options outstanding December 31, 2008
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO outstanding_options (year, options_outstanding) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the stock-option scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()