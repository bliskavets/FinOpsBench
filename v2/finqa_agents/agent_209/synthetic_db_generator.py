import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table to keep track of remaining unrecognized compensation expense for performance retention awards
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS compensation_expense (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            award_type TEXT NOT NULL,
            unrecognized_compensation_musd REAL NOT NULL  -- stored in millions of USD
        );
        """
    )

    # Table to keep track of the number of non-vested shares outstanding for each award type on each report date
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nonvested_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            award_type TEXT NOT NULL,
            shares_thousand REAL NOT NULL  -- stored in thousands of shares
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the minimal amount of data required to answer the question.
    The figures come directly from the scenario description supplied in the prompt.
    """
    cur = conn.cursor()
    # Clean existing rows (idempotent generator)
    cur.execute("DELETE FROM compensation_expense;")
    cur.execute("DELETE FROM nonvested_awards;")

    # Data for December 31, 2009 performance retention awards
    cur.execute(
        """
        INSERT INTO compensation_expense (report_date, award_type, unrecognized_compensation_musd)
        VALUES (?,?,?);
        """,
        ("2009-12-31", "performance_retention", 22.0),
    )

    cur.execute(
        """
        INSERT INTO nonvested_awards (report_date, award_type, shares_thousand)
        VALUES (?,?,?);
        """,
        ("2009-12-31", "performance_retention", 1060.0),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the environment.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Remove existing DB to start fresh (makes the script idempotent)
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)
        seed_data(conn)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
