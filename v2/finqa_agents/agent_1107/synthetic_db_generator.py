import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a simple SQLite database containing cumulative return information
    for Cadence Design Systems, S&P 500, Nasdaq Composite and S&P Information
    Technology for the dates provided in the scenario.
    """

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to make the generator idempotent
    cur.execute("DROP TABLE IF EXISTS cumulative_returns;")

    # Create table with a composite primary key (entity, date)
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            entity TEXT NOT NULL,
            date TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (entity, date)
        );
        """
    )

    # Data from the scenario table
    data = {
        "cadence design systems inc.": {
            "12/28/02": 100.00,
            "1/3/04": 149.92,
            "1/1/05": 113.38,
            "12/31/05": 138.92,
            "12/30/06": 147.04,
            "12/29/07": 139.82,
        },
        "s & p 500": {
            "12/28/02": 100.00,
            "1/3/04": 128.68,
            "1/1/05": 142.69,
            "12/31/05": 149.70,
            "12/30/06": 173.34,
            "12/29/07": 182.87,
        },
        "nasdaq composite": {
            "12/28/02": 100.00,
            "1/3/04": 149.75,
            "1/1/05": 164.64,
            "12/31/05": 168.60,
            "12/30/06": 187.83,
            "12/29/07": 205.22,
        },
        "s & p information technology": {
            "12/28/02": 100.00,
            "1/3/04": 147.23,
            "1/1/05": 150.99,
            "12/31/05": 152.49,
            "12/30/06": 165.32,
            "12/29/07": 192.28,
        },
    }

    # Insert data into the database
    rows = [
        (entity, date, value)
        for entity, date_values in data.items()
        for date, value in date_values.items()
    ]

    cur.executemany(
        "INSERT INTO cumulative_returns(entity, date, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the Cadence vs S&P 500 question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
