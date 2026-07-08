import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a minimal SQLite DB holding the numerical facts needed for the question."""

    # Ensure the parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # One simple table that stores monetary figures (in millions)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tax_figures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                as_of_date TEXT NOT NULL,     -- e.g. '2007-12-31'
                item TEXT NOT NULL,           -- descriptive key, e.g. 'unrecognized_tax_benefits'
                amount_million REAL NOT NULL  -- monetary value in millions
            )
            """
        )

        # Clear any pre-existing rows (to keep the generator idempotent)
        cur.execute("DELETE FROM tax_figures")

        # Insert the core facts drawn from the scenario
        data_rows = [
            ("2007-12-31", "unrecognized_tax_benefits", 200.0),
            ("2007-12-31", "interest_and_penalties_liability", 36.0),
        ]
        cur.executemany(
            "INSERT INTO tax_figures (as_of_date, item, amount_million) VALUES (?, ?, ?)",
            data_rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
