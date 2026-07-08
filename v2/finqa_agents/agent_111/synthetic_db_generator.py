import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator ("base" version)
# ---------------------------------------------------------------------------
# The goal of this generator is to build the minimal schema that is sufficient
# to answer the question:
#   "What is the growth rate of the average total short-duration advances from
#    2012 to 2013?"
#
# We therefore create a single table that stores the (in millions) average
# short-duration advances broken down by category and year.  Although the
# question only requires the *total* category, we also store the U.S. and
# non-U.S. categories to reflect the information available in the text and to
# make the schema a bit more realistic (and reusable for potential future
# questions).
# ---------------------------------------------------------------------------

DATA = [
    # category, year, value (in millions)
    ("us",  2011, 1994),
    ("us",  2012, 1972),
    ("us",  2013, 2356),

    ("non_us", 2011, 1585),
    ("non_us", 2012, 1393),
    ("non_us", 2013, 1393),

    ("total", 2011, 3579),
    ("total", 2012, 3365),
    ("total", 2013, 3749),
]


def build_db(path: Path):
    # If the file already exists, we overwrite it (start from scratch).
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema.
    cur.execute(
        """
        CREATE TABLE avg_short_duration_advances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,   -- e.g., 'us', 'non_us', 'total'
            year      INTEGER NOT NULL,
            value_mn  REAL NOT NULL   -- value expressed in millions
        );
        """
    )

    # Insert synthetic rows.
    cur.executemany(
        "INSERT INTO avg_short_duration_advances (category, year, value_mn) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main(db_path: str):
    build_db(Path(db_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database with short-duration advance data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
