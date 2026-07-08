import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the basic environment (step 2)
# It builds a minimal schema that is just sufficient to answer the question:
#   "What percentage of total consolidated revenues was the GFS segment in 2016?"
#
# The schema consists of a single table `segment_revenues` with the following columns:
#   id      INTEGER PRIMARY KEY AUTOINCREMENT
#   segment TEXT    -- e.g. "gfs", "ifs", "total consolidated revenues"
#   year    INTEGER -- fiscal year
#   amount  REAL    -- revenue amount in millions
#
# For realism we insert data for three years (2015–2017) for four logical "segments".
# Only the 2016 rows are actually necessary, but the extra data will allow the task to
# be extended later on without touching this generator.

DATA = [
    # year 2017
    ("ifs", 2017, 4630),
    ("gfs", 2017, 4138),
    ("corporate and other", 2017, 355),
    ("total consolidated revenues", 2017, 9123),
    # year 2016
    ("ifs", 2016, 4525),
    ("gfs", 2016, 4250),
    ("corporate and other", 2016, 466),
    ("total consolidated revenues", 2016, 9241),
    # year 2015
    ("ifs", 2015, 3809),
    ("gfs", 2015, 2361),
    ("corporate and other", 2015, 426),
    ("total consolidated revenues", 2015, 6596),
]


def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing table if any (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS segment_revenues")

    # Create the schema
    cur.execute(
        """
        CREATE TABLE segment_revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # Insert the synthetic data
    cur.executemany(
        "INSERT INTO segment_revenues (segment, year, amount) VALUES (?,?,?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
