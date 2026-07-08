import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script generates a small sqlite database containing the cumulative return
# indices that appear in the scenario description.  The values are sufficient to
# compute the cumulative return of LKQ Corporation over the five-year period
# that ends on 2012-12-31.
# -----------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE cumulative_returns (
    company TEXT NOT NULL,
    date    TEXT NOT NULL,   -- stored as ISO-8601 string YYYY-MM-DD
    index_value REAL NOT NULL,
    PRIMARY KEY (company, date)
);
"""

DATA = [
    # LKQ Corporation
    ("lkq corporation", "2007-12-31", 100),
    ("lkq corporation", "2008-12-31", 55),
    ("lkq corporation", "2009-12-31", 93),
    ("lkq corporation", "2010-12-31", 108),
    ("lkq corporation", "2011-12-31", 143),
    ("lkq corporation", "2012-12-31", 201),

    # NASDAQ (U.S.) Index
    ("nasdaq stock market ( u.s. ) index", "2007-12-31", 100),
    ("nasdaq stock market ( u.s. ) index", "2008-12-31", 59),
    ("nasdaq stock market ( u.s. ) index", "2009-12-31", 86),
    ("nasdaq stock market ( u.s. ) index", "2010-12-31", 100),
    ("nasdaq stock market ( u.s. ) index", "2011-12-31", 98),
    ("nasdaq stock market ( u.s. ) index", "2012-12-31", 114),

    # Peer Group composite
    ("peer group", "2007-12-31", 100),
    ("peer group", "2008-12-31", 83),
    ("peer group", "2009-12-31", 100),
    ("peer group", "2010-12-31", 139),
    ("peer group", "2011-12-31", 187),
    ("peer group", "2012-12-31", 210),
]


def build_database(db_path: Path):
    """Creates the sqlite database and populates it with the table & seed data."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA)

    # Populate with seed data
    cur.executemany(
        "INSERT INTO cumulative_returns (company, date, index_value) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
