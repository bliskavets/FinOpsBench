import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the data
# needed to answer the question:
#   "What is the ROI of an investment in the O'Reilly Automotive Inc. from
#    2010 to 2011?"
#
# A single table called "cumulative_total_return" is created.  It stores the
# cumulative $100-investment values for each entity (company or index) on
# several year-end dates.  The ROI can be derived by selecting the two rows that
# correspond to the start and end dates, then performing the standard ROI
# formula.
# -----------------------------------------------------------------------------

DATA = [
    (
        "o'reilly automotive inc .",
        "december 31 , 2010",
        100,
    ),
    (
        "o'reilly automotive inc .",
        "december 31 , 2011",
        132,
    ),
    (
        "o'reilly automotive inc .",
        "december 31 , 2012",
        148,
    ),
    (
        "o'reilly automotive inc .",
        "december 31 , 2013",
        213,
    ),
    (
        "o'reilly automotive inc .",
        "december 31 , 2014",
        319,
    ),
    (
        "o'reilly automotive inc .",
        "december 31 , 2015",
        419,
    ),
    ("s&p 500 retail index", "december 31 , 2010", 100),
    ("s&p 500 retail index", "december 31 , 2011", 103),
    ("s&p 500 retail index", "december 31 , 2012", 128),
    ("s&p 500 retail index", "december 31 , 2013", 185),
    ("s&p 500 retail index", "december 31 , 2014", 203),
    ("s&p 500 retail index", "december 31 , 2015", 252),
    ("s&p 500", "december 31 , 2010", 100),
    ("s&p 500", "december 31 , 2011", 100),
    ("s&p 500", "december 31 , 2012", 113),
    ("s&p 500", "december 31 , 2013", 147),
    ("s&p 500", "december 31 , 2014", 164),
    ("s&p 500", "december 31 , 2015", 163),
]


def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    # Remove existing db if present to ensure idempotency during regeneration
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        # Create table
        cursor.execute(
            """
            CREATE TABLE cumulative_total_return (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity TEXT NOT NULL,
                report_date TEXT NOT NULL,
                value REAL NOT NULL,
                UNIQUE(entity, report_date)
            )
            """
        )

        # Insert rows
        cursor.executemany(
            "INSERT OR IGNORE INTO cumulative_total_return (entity, report_date, value) VALUES (?, ?, ?)",
            DATA,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for cumulative total shareholder return data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
