import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create SQLite database and populate it with cumulative return data."""
    # Ensure the parent directory exists (the runner might provide a nested path)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS cumulative_returns")

    # A simple schema for the baseline environment
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            entity TEXT NOT NULL,
            year   INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            PRIMARY KEY (entity, year)
        )
        """
    )

    # Insert the data exactly as it appears in the scenario table
    data = {
        "cme group inc.": {
            2006: 139.48,
            2007: 188.81,
            2008: 58.66,
            2009: 96.37,
            2010: 93.73,
        },
        "s&p 500": {
            2006: 115.80,
            2007: 122.16,
            2008: 76.96,
            2009: 97.33,
            2010: 111.99,
        },
        "old peer group": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 87.61,
        },
        "new peer group": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 87.61,
        },
    }

    for entity, yearly_data in data.items():
        for year, value in yearly_data.items():
            cur.execute(
                "INSERT INTO cumulative_returns (entity, year, cumulative_value) VALUES (?, ?, ?)",
                (entity, year, value),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database with cumulative returns table.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
