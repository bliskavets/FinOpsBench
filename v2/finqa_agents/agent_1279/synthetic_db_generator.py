import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create a minimal synthetic finance DB with berth counts needed to
    calculate the % growth between 2007 and 2011 for Europe. Only the
    information strictly required for the task is inserted at this stage.
    """
    # Ensure folder exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS region_berths;")

    # Simple schema: berth counts by region & year
    cur.execute(
        """
        CREATE TABLE region_berths (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            region  TEXT NOT NULL,
            year    INTEGER NOT NULL,
            berths  INTEGER NOT NULL
        );
        """
    )

    # Insert only the rows required to compute the 2007→2011 growth for Europe
    rows = [
        ("Europe", 2007, 100_000),
        ("Europe", 2011, 155_000),
    ]

    cur.executemany("INSERT INTO region_berths (region, year, berths) VALUES (?, ?, ?);", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for berth growth scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    create_db(args.output)
