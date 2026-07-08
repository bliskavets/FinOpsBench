import argparse
import sqlite3

def create_db(db_path: str):
    """Create a simple SQLite database with the minimal schema and data
    required to answer the question about the percent change in net revenue
    between 2010 and 2011.

    Schema
    ------
    financial_data
        id      INTEGER PRIMARY KEY AUTOINCREMENT
        year    INTEGER NOT NULL
        metric  TEXT    NOT NULL  -- e.g. "net_revenue"
        amount  REAL    NOT NULL  -- amount in millions
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS financial_data")

    # Create the table
    cur.execute(
        """
        CREATE TABLE financial_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # Insert the two rows necessary for the question
    data_rows = [
        (2010, "net_revenue", 1043.7),
        (2011, "net_revenue", 886.2),
    ]
    cur.executemany(
        "INSERT INTO financial_data (year, metric, amount) VALUES (?, ?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()