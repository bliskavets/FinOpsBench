import argparse
import os
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script builds a small SQLite database that mirrors the information that
# appears in the disclosure table inside the scenario description.  Only the
# data required to answer the target question is stored, but we keep the full
# set of rows/years from the original table so that additional reasoning steps
# can be built on top of it in later stages.
# -----------------------------------------------------------------------------

TABLE_DATA = [
    # obligation_type , year , amount_in_millions
    ("lease obligations", 2015, 142),
    ("lease obligations", 2016, 106),
    ("lease obligations", 2017, 84),
    ("lease obligations", 2018, 63),
    ("lease obligations", 2019, 45),
    ("lease obligations", 2020, 91),  # mapping "thereafter" to 2020 for db simplicity

    ("purchase obligations", 2015, 3266),
    ("purchase obligations", 2016, 761),
    ("purchase obligations", 2017, 583),
    ("purchase obligations", 2018, 463),
    ("purchase obligations", 2019, 422),
    ("purchase obligations", 2020, 1690),

    ("total", 2015, 3408),
    ("total", 2016, 867),
    ("total", 2017, 667),
    ("total", 2018, 526),
    ("total", 2019, 467),
    ("total", 2020, 1781),
]

def create_database(path: str):
    """Create the SQLite database at the given path and populate it."""
    # Remove the database if it already exists so that we always start clean
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE commitments (
            obligation_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (obligation_type, year)
        );
        """
    )

    # Populate data
    cur.executemany(
        "INSERT INTO commitments (obligation_type, year, amount_millions) VALUES (?, ?, ?);",
        TABLE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
