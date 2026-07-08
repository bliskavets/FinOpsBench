import argparse
import sqlite3
import os

def create_database(db_path: str):
    # Ensure the directory for the db exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (allows repeated runs)
    cur.execute("""
        DROP TABLE IF EXISTS pud_changes;
    """)

    # Create a very small schema sufficient for the task
    cur.execute("""
        CREATE TABLE pud_changes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,   -- e.g., extensions_and_discoveries, proved_undeveloped_reserves
            region   TEXT    NOT NULL,   -- u.s., canada, total, etc.
            amount   REAL    NOT NULL    -- stored in mmboe
        );
    """)

    # Insert the handful of rows our initial solution relied on
    rows = [
        # Extensions & Discoveries for 2014 (Total column)
        (2014, 'extensions_and_discoveries', 'total', 161.0),
        # Proved undeveloped reserves – end of 2013 (Total column)
        (2013, 'proved_undeveloped_reserves', 'total', 701.0),
        # Proved undeveloped reserves – end of 2014 (Total column)
        (2014, 'proved_undeveloped_reserves', 'total', 689.0),
    ]

    cur.executemany(
        "INSERT INTO pud_changes (year, category, region, amount) VALUES (?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for Devon Energy PUD reserves question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
