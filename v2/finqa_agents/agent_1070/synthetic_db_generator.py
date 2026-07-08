import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a lightweight SQLite database that stores the number of "doors" (i.e.
points of sale) per geographic location for Ralph-Lauren–branded products as of
March 31 2012.  From this table the percentage of worldwide doors located in the
Americas can be derived.

Only the single table that is essential for the current task is generated.  In
later steps a richer schema will be introduced in the augmented version.
"""

def build_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS distribution_doors")

    # Core table: number of doors by geographic location
    cur.execute(
        """
        CREATE TABLE distribution_doors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            doors INTEGER NOT NULL
        )
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    rows = [
        ("the americas", 6587),
        ("europe", 4377),
        ("asia", 83),
        ("total", 11047),  # explicit total row, mirrors the original disclosure
    ]

    cur.executemany(
        "INSERT INTO distribution_doors (location, doors) VALUES (?, ?)", rows
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    output_path = Path(args.output)
    if output_path.parent != Path(""):
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Establish connection and build DB
    con = sqlite3.connect(str(output_path))
    try:
        build_schema(con)
        populate_data(con)
    finally:
        con.close()

    print(f"Synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()