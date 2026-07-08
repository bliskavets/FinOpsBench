import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema that is required for the question.

    The question asks for the *total* amount of "allowance for borrowed funds
    used during construction" for the years 2018-2016.  We therefore model a
    single table that stores yearly allowance amounts by type.
    """
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS construction_allowances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            allowance_type TEXT NOT NULL,   -- e.g. "borrowed" / "other"
            amount INTEGER NOT NULL         -- store as simple integer dollars
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the table with the synthetic data extracted from the scenario."""
    data = [
        # allowance_type "borrowed"
        (2018, "borrowed", 13),
        (2017, "borrowed", 8),
        (2016, "borrowed", 6),
        # allowance_type "other" (included so that a future agent must filter)
        (2018, "other", 24),
        (2017, "other", 19),
        (2016, "other", 15),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO construction_allowances (year, allowance_type, amount)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # (Re)create DB from scratch each run
    if Path(args.output).exists():
        Path(args.output).unlink()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()