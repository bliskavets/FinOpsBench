import argparse
import sqlite3
from pathlib import Path

# Hard-coded data extracted from the disclosure – only the facts required to
# answer the target question are persisted.  Additional, unrelated items will be
# added later in the augmented generator.
COMMITMENT_ROWS = [
    # category, year, amount in millions
    ("commercial", 2007, 39171.0),
    ("consumer", 2007, 10875.0),
    ("commercial real estate", 2007, 2734.0),
    ("other", 2007, 567.0),

    ("commercial", 2006, 31009.0),
    ("consumer", 2006, 10495.0),
    ("commercial real estate", 2006, 2752.0),
    ("other", 2006, 579.0),
]

def build_schema(cursor: sqlite3.Cursor):
    """Create tables for the synthetic finance database."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            UNIQUE(category, year)
        )
        """
    )


def populate_data(cursor: sqlite3.Cursor):
    """Insert the minimal rows needed to solve the task."""
    cursor.executemany(
        """INSERT OR REPLACE INTO commitments (category, year, amount_millions)
               VALUES (?, ?, ?)""",
        COMMITMENT_ROWS,
    )


def generate_db(db_path: Path):
    """Generate the SQLite database at the specified location."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        build_schema(cur)
        populate_data(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for agent testing.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination SQLite file path.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directories exist
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    generate_db(db_path)
    print(f"Synthetic database written to {db_path.resolve()}")


if __name__ == "__main__":
    main()
