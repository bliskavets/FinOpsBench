import argparse
import sqlite3

# ------------------------------------------------------------------------------
# Synthetic Database Generator (Step 2)
# ------------------------------------------------------------------------------
# This script builds the *minimal* SQLite database necessary to answer the
# question: "what is the ratio of the warehouse space to the switching centers
# in square feet".
#
# We only need one table: facility_sizes
# Columns:
#   - facility_type TEXT PRIMARY KEY
#   - approximate_number INTEGER  (the "approximate number" column from the table)
#   - approximate_size_sqft INTEGER (the "approximate size in square feet")
#
# The values are taken directly from the scenario’s table snippet.  We do *not*
# add any extra distracting data at this stage – that will come in the
# augmented generator.
# ------------------------------------------------------------------------------

data = [
    ("switching centers", 61, 1_300_000),
    ("data centers", 6, 500_000),
    ("call center", 17, 1_300_000),
    ("warehouses", 21, 500_000),
]

def build_database(db_path: str):
    # Connect (will create if not exists)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS facility_sizes;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE facility_sizes (
            facility_type TEXT PRIMARY KEY,
            approximate_number INTEGER,
            approximate_size_sqft INTEGER
        );
        """
    )

    # Insert the rows
    cur.executemany(
        "INSERT INTO facility_sizes VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
