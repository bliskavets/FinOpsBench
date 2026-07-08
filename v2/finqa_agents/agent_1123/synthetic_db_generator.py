import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator for the refinery-capacity scenario.
# ---------------------------------------------------------------------------
# The database only needs to contain what is required to answer the question
# "What percentage of crude-oil refining capacity is located in Robinson, Illinois?"
# Hence, the schema is deliberately minimal: a single table that lists each
# refinery and its daily crude-oil refining capacity for the year 2008.
# ---------------------------------------------------------------------------

CAPACITY_ROWS = [
    ("Garyville, Louisiana", 256),
    ("Catlettsburg, Kentucky", 226),
    ("Robinson, Illinois", 204),
    ("Detroit, Michigan", 102),
    ("Canton, Ohio", 78),
    ("Texas City, Texas", 76),
    ("St. Paul Park, Minnesota", 74),
]


def create_schema(conn: sqlite3.Connection):
    """Create the schema needed for the task."""
    conn.executescript(
        """
        DROP TABLE IF EXISTS refinery_capacity;
        CREATE TABLE refinery_capacity (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            location        TEXT NOT NULL,         -- e.g. "Robinson, Illinois"
            capacity_2008   INTEGER NOT NULL      -- thousands of barrels per day
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data rows into the database."""
    conn.executemany(
        "INSERT INTO refinery_capacity (location, capacity_2008) VALUES (?, ?);",
        CAPACITY_ROWS,
    )
    conn.commit()


def build_database(db_path: Path):
    """Create and populate the sqlite database at the given path."""
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic sqlite DB for refinery capacity scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved.")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
