import argparse
import sqlite3
import os


def initialise_database(conn):
    """Create schema and populate with minimal data necessary for the task."""
    cur = conn.cursor()

    # Create a single table to hold the permitted ranges for each pension asset class
    cur.execute(
        """
        CREATE TABLE asset_class_ranges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class TEXT NOT NULL,
            min_percent INTEGER NOT NULL,
            max_percent INTEGER NOT NULL
        );
        """
    )

    # Core dataset – just enough to solve the question, but already realistic
    rows = [
        ("U.S. Equities", 15, 36),
        ("International Equities", 10, 29),
        ("Fixed Income Securities", 25, 50),
        ("Alternative Investments", 10, 25),
    ]
    cur.executemany(
        "INSERT INTO asset_class_ranges (asset_class, min_percent, max_percent) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    # Overwrite existing file so reruns are deterministic
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        initialise_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
