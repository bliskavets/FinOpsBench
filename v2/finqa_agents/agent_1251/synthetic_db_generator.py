import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (non-augmented version)
# -----------------------------------------------------------------------------
# The purpose of this script is to build a minimal SQLite database that
# contains just enough information to compute the ratio between the square
# footage of call centers and switching centers described in the scenario.  
# -----------------------------------------------------------------------------

PROPERTIES_DATA = [
    # name, approximate_number, size_in_sqft
    ("switching centers", 57, 1_400_000),
    ("data centers", 8, 600_000),
    ("call center", 16, 1_300_000),
    ("warehouses", 16, 500_000),
]

def build_schema(conn: sqlite3.Connection):
    """Creates the required table schema."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            approximate_number INTEGER NOT NULL,
            size_sqft INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populates the table with the hard-coded rows needed for the task."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO properties (name, approximate_number, size_sqft) VALUES (?, ?, ?);",
        PROPERTIES_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
