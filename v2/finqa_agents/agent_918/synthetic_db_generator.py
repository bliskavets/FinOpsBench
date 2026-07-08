import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table capturing collaboration revenue by partner and year (amounts in millions USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collaboration_revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            partner TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Table capturing the grand total revenue by year (amounts in millions USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_revenue (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert collaboration revenue rows (amounts taken from the scenario table)
    data_collab = [
        (2009, "sanofi-aventis", 247.2),
        (2009, "bayer healthcare", 67.3),
        (2008, "sanofi-aventis", 154.0),
        (2008, "bayer healthcare", 31.2),
    ]
    cur.executemany(
        "INSERT INTO collaboration_revenue (year, partner, amount_millions) VALUES (?,?,?);",
        data_collab,
    )

    # Insert total revenue rows
    data_total = [
        (2009, 379.3),
        (2008, 238.5),
    ]
    cur.executemany(
        "INSERT INTO total_revenue (year, amount_millions) VALUES (?,?);",
        data_total,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each time

    conn = sqlite3.connect(str(db_path))

    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
