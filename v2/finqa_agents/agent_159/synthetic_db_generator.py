import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator for the financial scenario.
# ---------------------------------------------------------------------------
# This script builds a **minimal** SQLite database that contains exactly the
# information required to compute the answer for the current question:
#     "what is the basic net income ( loss ) attributable to common shareholders
#      as a percentage of diluted net income ( loss ) attributable to common
#      shareholders in 2008?"
#
# The database will be expanded in further steps, but for now we only need to
# store the 2008 values for the two metrics involved.
# ---------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Creates a small SQLite database with 2008 financial metrics."""

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove any existing file to get a clean build each run
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough at this stage.  We will complicate the schema
    # in the augmented version.
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Insert the values taken from the markdown table in the scenario.
    rows = [
        (
            "basic net income (loss) attributable to common shareholders",
            2008,
            48777.0,
        ),
        (
            "diluted net income (loss) attributable to common shareholders",
            2008,
            51417.0,
        ),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (metric_name, year, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
