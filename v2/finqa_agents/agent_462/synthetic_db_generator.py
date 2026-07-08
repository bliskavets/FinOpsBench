import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (simple version)
# ---------------------------------------------------------------------------
# Creates a tiny SQLite database that contains exactly the information needed
# to compute the percentage change in rental expense from 2016 to 2017.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cur = conn.cursor()

    # Table holding the yearly rental expense figures (in million USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_expenses (
            year INTEGER PRIMARY KEY,
            expense_million INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that will be queried by the agent/tools."""

    # The values mirror the figures in the narrative:
    # 2016 -> 212 M, 2017 -> 247 M, 2018 -> 300 M
    data = [
        (2016, 212),
        (2017, 247),
        (2018, 300),  # 2018 is not required for the answer but adds realism
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO rental_expenses(year, expense_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def generate_db(output_path: Path):
    # Ensure the parent directory exists
    if output_path.exists():
        output_path.unlink()  # recreate from scratch each time
    output_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for rental expense task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create")
    args = parser.parse_args()

    generate_db(Path(args.output))
