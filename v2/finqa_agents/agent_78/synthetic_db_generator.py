import argparse
import sqlite3
from pathlib import Path

# Values are taken from the scenario table.  
# For the purpose of the synthetic environment we only need the three yearly
# additions that are necessary to compute the requested average.
ADDITION_RECORDS = [
    # year, amount (in USD)
    (2007, 96454),   # additions following the 2006 closing balance
    (2008, 101321),
    (2009, 103698)
]


def build_db(db_path: Path):
    """Create the SQLite database with the minimal schema required for the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (allows easy re-generation during testing)
    cur.execute("DROP TABLE IF EXISTS additions")

    # Simple schema: one row per year with the total additions for that year
    cur.execute(
        """
        CREATE TABLE additions (
            year INTEGER PRIMARY KEY,
            amount INTEGER NOT NULL
        )
        """
    )

    cur.executemany("INSERT INTO additions (year, amount) VALUES (?, ?)", ADDITION_RECORDS)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite database will be stored.",
    )
    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure the directory exists
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)


if __name__ == "__main__":
    main()
