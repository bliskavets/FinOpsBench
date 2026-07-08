import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a minimal SQLite database containing Adobe's 'other assets' figures
    for fiscal years 2008 and 2009. The amounts are stored in thousands of
    U.S. dollars to be consistent with the source disclosure.
    """
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re-)create the database
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table for the needed data
    cur.execute(
        """
        CREATE TABLE other_assets (
            fiscal_year INTEGER PRIMARY KEY,
            amount_thousands REAL NOT NULL -- stored in thousands of USD
        )
        """
    )

    # Insert the two records required to compute the growth rate
    data = [
        (2008, 216_529),  # FY 2008 amount in thousands
        (2009, 191_265),  # FY 2009 amount in thousands
    ]
    cur.executemany("INSERT INTO other_assets VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for Adobe 'other assets' example"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()