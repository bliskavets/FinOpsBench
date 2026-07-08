import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_notional (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            instrument_type TEXT NOT NULL,  -- e.g. 'foreign_currency_hedge', 'interest_rate_swap'
            notional_million REAL NOT NULL  -- store every notional in millions for easy comparison
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows sufficient to answer the question.

    We include multiple years to avoid a trivially small dataset, but only the
    2012 values are actually required to compute the expected ratio (they map
    to the numbers shown in the scenario text).
    """
    rows = [
        # Year 2012 (values needed for the answer)
        (2012, "foreign_currency_hedge", 1300.0),  # 1.3 billion → 1 300 million
        (2012, "interest_rate_swap", 503.0),       # 503 million

        # Additional year (distractor / extra context)
        (2011, "foreign_currency_hedge", 1700.0),
        (2011, "interest_rate_swap", 450.0),
    ]

    conn.executemany(
        "INSERT INTO derivative_notional (year, instrument_type, notional_million) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def generate_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists (useful when invoked from other locations)
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(db_path)


if __name__ == "__main__":
    main()
