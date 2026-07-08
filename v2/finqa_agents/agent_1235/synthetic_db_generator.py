import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Creates an SQLite database with bitumen reserve data needed for the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists for idempotency when re-running
    cur.execute("DROP TABLE IF EXISTS bitumen_reserves")

    # Simple schema adequate to answer the question
    cur.execute(
        """
        CREATE TABLE bitumen_reserves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million_barrels REAL NOT NULL
        )
        """
    )

    # Insert the 2008 data extracted from the scenario
    data_2008 = [
        (2008, "beginning_of_year", 421.0),
        (2008, "revisions", -30.0),
        (2008, "extensions_discoveries_additions", 6.0),
        (2008, "production", -9.0),
        (2008, "end_of_year", 388.0),
    ]

    cur.executemany(
        "INSERT INTO bitumen_reserves (year, category, amount_million_barrels) VALUES (?, ?, ?)",
        data_2008,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    # Ensure the directory exists
    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # remove existing file to have a clean build
    create_db(str(db_file))


if __name__ == "__main__":
    main()
