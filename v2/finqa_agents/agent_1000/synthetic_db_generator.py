import argparse
import sqlite3
from pathlib import Path

# Raw synthetic values extracted from the scenario
# year -> deduction amount (absolute value, i.e. without the leading minus sign)
RAW_DEDUCTIONS = {
    2004: 1390,
    2005: 15244,
    2006: 12807,
}


def create_schema(conn: sqlite3.Connection):
    """Create a minimal schema that stores yearly deductions."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_deductions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            amount  REAL    NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic yearly deductions into the database."""
    conn.executemany(
        "INSERT INTO yearly_deductions (year, amount) VALUES (?, ?)",
        [(year, amount) for year, amount in RAW_DEDUCTIONS.items()],
    )
    conn.commit()


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()
    db_path = Path(args.output)
    # Ensure the parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_database(db_path)


if __name__ == "__main__":
    main()
