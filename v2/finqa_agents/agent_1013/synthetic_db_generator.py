import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema necessary to store quarterly high/low stock prices."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            period TEXT NOT NULL,   -- e.g., 'quarter ended june 30'
            high REAL NOT NULL,
            low REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data that match the scenario narrative.
    Besides the row required to answer the task, we add the remaining rows
    from the disclosure so that the DB looks realistic.
    """
    rows = [
        (2004, "quarter ended march 31", 13.12, 9.89),
        (2004, "quarter ended june 30", 16.00, 11.13),  # <- target row
        (2004, "quarter ended september 30", 15.85, 13.10),
        (2004, "quarter ended december 31", 18.75, 15.19),
        (2003, "quarter ended march 31", 5.94, 3.55),
        (2003, "quarter ended june 30", 9.90, 5.41),
        (2003, "quarter ended september 30", 11.74, 8.73),
        (2003, "quarter ended december 31", 12.00, 9.59),
    ]

    conn.executemany(
        """
        INSERT INTO quarterly_prices (year, period, high, low)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove existing file to create afresh

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
