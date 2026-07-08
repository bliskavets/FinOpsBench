import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a synthetic finance database with the minimal structure needed
    to recover 2001 North-American revenues.

    The database purposefully stores only gross margin and margin percentage.
    Revenue must be derived (later) by combining these two fields, keeping the
    reasoning multi-hop.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency for repeated runs)
    cur.execute("DROP TABLE IF EXISTS region_gross_margin;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE region_gross_margin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            year INTEGER NOT NULL,
            gross_margin_million REAL NOT NULL,
            margin_percent REAL NOT NULL
        );
        """
    )

    # Insert synthetic rows – only a subset is strictly needed, but we add a few
    # extra to make the DB look realistic.
    rows = [
        ("north america", 2001, 912.0, 25.0),
        ("north america", 2000, 844.0, 25.0),
        ("south america", 2001, 522.0, 30.0),
        ("south america", 2000, 416.0, 36.0),
        ("caribbean", 2001, 457.0, 25.0),
        ("caribbean", 2000, 226.0, 21.0),
        ("europe/africa", 2001, 310.0, 22.0),
        ("europe/africa", 2000, 371.0, 29.0),
        ("asia", 2001, 101.0, 15.0),
        ("asia", 2000, 138.0, 22.0)
    ]

    cur.executemany(
        "INSERT INTO region_gross_margin (region, year, gross_margin_million, margin_percent) VALUES (?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for north-american revenue question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
