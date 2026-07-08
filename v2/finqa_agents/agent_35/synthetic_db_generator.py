import argparse
import os
import sqlite3

# Raw data extracted from the scenario table
DATA = {
    "state street corporation": [100, 49, 55, 58, 52, 61],
    "s&p 500 index": [100, 63, 80, 92, 94, 109],
    "s&p financial index": [100, 45, 52, 59, 49, 63]
}
YEARS = [2007, 2008, 2009, 2010, 2011, 2012]

def create_db(db_path: str):
    """Creates an sqlite database with a single table that stores yearly cumulative
    shareholder returns for each entity mentioned in the scenario."""

    # Remove old db if exists to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one row per (entity, year)
    cur.execute(
        """
        CREATE TABLE shareholder_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_return REAL NOT NULL
        );
        """
    )

    # Insert all data rows
    for entity, returns in DATA.items():
        for year, value in zip(YEARS, returns):
            cur.execute(
                "INSERT INTO shareholder_returns (entity, year, cumulative_return) VALUES (?,?,?);",
                (entity.lower(), year, value)
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for shareholder returns")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite database")
    args = parser.parse_args()

    create_db(args.output)

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
