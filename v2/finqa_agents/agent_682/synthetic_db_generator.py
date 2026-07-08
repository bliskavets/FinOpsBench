import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal SQLite database that is sufficient to
answer the question: "what portion of the final purchase price is related to
developed technology?"

Schema (very small for the base environment):
    purchase_price_allocation(
        id INTEGER PRIMARY KEY,
        category TEXT NOT NULL,
        amount REAL NOT NULL  -- stored in thousands USD, mirroring source
    )

Only the figures that appear in the original table are inserted.  Those numbers
are exactly the ones used in the initial solution.
"""

def build_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database from scratch each time for determinism
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the rows exactly as seen in the disclosure
    rows = [
        (1, "net tangible assets acquired as of september 18 2007", 2800.0),
        (2, "developed technology and know how", 12300.0),
        (3, "customer relationship", 17000.0),
        (4, "trade name", 2800.0),
        (5, "deferred income tax liabilities net", -9500.0),
        (6, "goodwill", 47800.0),
        (7, "final purchase price", 73200.0),
    ]

    cur.executemany("INSERT INTO purchase_price_allocation VALUES (?, ?, ?);", rows)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for base environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
