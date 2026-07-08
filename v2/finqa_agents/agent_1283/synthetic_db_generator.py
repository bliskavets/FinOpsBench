"""synthetic_db_generator.py
Creates a small SQLite database that contains the inventory figures
needed to answer the question.  The script can be run as

    python synthetic_db_generator.py --output synthetic_finance.db

and will generate (or overwrite) the specified SQLite file with a single
`inventories` table.

The minimal structure is kept intentionally simple for the first version
of the environment.  A more complex variant will be produced in the
augmented generator.
"""

import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection, overwriting existing file if present."""
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the inventories table."""
    conn.execute(
        """
        CREATE TABLE inventories (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rows required for 2006 and 2007 inventories."""
    rows = [
        # 2007 data (amounts in millions of dollars)
        (2007, "raw_materials_and_packaging", 1154.2),
        (2007, "work_in_progress", 95.2),
        (2007, "finished_goods", 1008.1),
        (2007, "supplies_and_other", 91.0),
        (2007, "total", 2348.5),
        # 2006 data
        (2006, "raw_materials_and_packaging", 985.0),
        (2006, "work_in_progress", 97.4),
        (2006, "finished_goods", 923.6),
        (2006, "supplies_and_other", 124.6),
        (2006, "total", 2130.6),
    ]
    conn.executemany("INSERT INTO inventories (year, category, amount) VALUES (?, ?, ?);", rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB for the inventory task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = create_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
