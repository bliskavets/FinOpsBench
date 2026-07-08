import argparse
import sqlite3
from pathlib import Path

def create_schema(cur):
    """Create minimal schema needed for the task (balance sheet figures)."""
    cur.execute("""
        CREATE TABLE IF NOT EXISTS balance_sheet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
    """)


def populate_data(cur):
    """Insert the synthetic data necessary to compute the required answer."""
    # Data derived from the scenario
    data = [
        (2007, "total current liabilities", 639.2),
        (2006, "total current liabilities", 682.0),
    ]
    cur.executemany(
        "INSERT INTO balance_sheet (fiscal_year, line_item, amount_millions) VALUES (?, ?, ?)",
        data,
    )


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create")
    args = parser.parse_args()

    main(args.output)