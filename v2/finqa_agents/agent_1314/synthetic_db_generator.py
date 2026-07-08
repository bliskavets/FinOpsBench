import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that holds the numbers required to
compute the percentage change in the excess of current cost over LIFO
cost between 2008 and 2009.

The schema purposefully focuses ONLY on data that will be needed later
by the tools.  Extra (distracting) years are included so that tool
writers / agents cannot simply grab the first or only row.
"""

SCHEMA_SQL = """
-- One table that tracks the company-specific LIFO reserve disclosure
CREATE TABLE IF NOT EXISTS inventory_costs (
    year INTEGER PRIMARY KEY,
    excess_current_over_lifo_million REAL -- Stored in millions of USD
);
"""

DATA_ROWS = [
    (2006, 1.5),   # Pre-merger year (distractor)
    (2007, 0.0),   # LIFO reserve reset to zero after the merger (distractor)
    (2008, 6.1),   # Value we need for the denominator
    (2009, 50.0)   # Value we need for the numerator
]


def build_db(db_path: Path):
    """Create the SQLite DB and populate it with synthetic rows."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.executescript(SCHEMA_SQL)
        # Clear existing data (if any) to make script idempotent.
        cur.execute("DELETE FROM inventory_costs;")
        cur.executemany(
            "INSERT INTO inventory_costs(year, excess_current_over_lifo_million) VALUES (?, ?);",
            DATA_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Synthetic finance DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
