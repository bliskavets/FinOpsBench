import argparse
import sqlite3
from pathlib import Path


def build_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task.

    We only store annual contribution‐expense figures for the company’s
    401(k) plan because the question is to compute the % change between two
    specific years (2005 → 2006).
    """
    cur = conn.cursor()

    # Drop the table if it already exists – makes the generator idempotent.
    cur.execute("DROP TABLE IF EXISTS contribution_expense")

    cur.execute(
        """
        CREATE TABLE contribution_expense (
            fiscal_year INTEGER PRIMARY KEY,
            amount_million REAL          -- stored in millions of USD
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the specific synthetic figures derived from the narrative."""
    rows = [
        (2005, 5.2),
        (2006, 5.7),
        # We include 2007 as well so that the DB looks more realistic and
        # provides an extra distractor row that is not needed to answer the
        # question.
        (2007, 5.7),
    ]
    conn.executemany(
        "INSERT INTO contribution_expense (fiscal_year, amount_million) VALUES (?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the 401(k) contribution–expense question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists.
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite the database.
    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
