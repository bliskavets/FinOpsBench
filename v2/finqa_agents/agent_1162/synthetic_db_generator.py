import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table capturing compensation expenses for various categories across years
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS compensation_expense (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_thousands REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert ONLY the data necessary to answer the question.

    The question we will eventually ask is: "what percent did restricted stock
    expense increase from 2004 to 2005?"  Therefore we need the restricted
    stock expense for the years 2004 and 2005.  We also add 2006 (not needed
    for the calculation but keeps the data realistic) and a couple of rows for
    a second category (stock options) so the table does not trivially reveal
    the answer.
    """
    rows = [
        # category, year, amount (in thousands)
        (2004, "restricted stock", 663),
        (2005, "restricted stock", 1677),
        (2006, "restricted stock", 2789),
        (2004, "stock options", 2014),
        (2005, "stock options", 2014),
        (2006, "stock options", 3273),
    ]
    conn.executemany(
        "INSERT INTO compensation_expense (year, category, amount_thousands) VALUES (?, ?, ?)",
        rows,
    )
    conn.commit()


def build_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_seed_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))