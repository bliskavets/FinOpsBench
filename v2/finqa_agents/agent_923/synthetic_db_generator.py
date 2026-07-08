import argparse
import sqlite3
from pathlib import Path

def create_non_trade_receivables_table(conn):
    """Create the NonTradeReceivables table in the provided SQLite connection."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS NonTradeReceivables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,   -- in ISO format YYYY-MM-DD
            amount_millions INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_sample_data(conn):
    """Insert the minimal rows required to answer the question."""
    data = [
        ("2005-09-24", 417),  # September 24, 2005
        ("2004-09-25", 276),  # September 25, 2004
    ]
    conn.executemany(
        "INSERT INTO NonTradeReceivables (report_date, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def generate_database(db_path: Path):
    """Create and populate the SQLite database located at db_path."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_non_trade_receivables_table(conn)
        populate_sample_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the QA task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_database(db_path)

    print(f"Synthetic finance database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
