import argparse
import sqlite3


def create_database(db_path: str):
    """Create an SQLite DB containing annual crack spread data needed for the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create the table from scratch for idempotency
    cur.execute("DROP TABLE IF EXISTS annual_crack_spreads")
    cur.execute(
        """
        CREATE TABLE annual_crack_spreads (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            region  TEXT    NOT NULL,
            year    INTEGER NOT NULL,
            spread  REAL    NOT NULL
        );
        """
    )

    # Insert the minimal data required to answer the question
    rows = [
        ("chicago lls 6-3-2-1", 2008, 3.27),
        ("us gulf coast lls 6-3-2-1", 2008, 2.45),
    ]
    cur.executemany(
        "INSERT INTO annual_crack_spreads (region, year, spread) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
